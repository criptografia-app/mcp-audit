#!/usr/bin/env python3
"""mcp-audit — audit MCP server config JSON for what each server can touch.

Stdlib only. Beta, defensive tool: reads a local config file, never connects
to the servers it describes, and never prints environment variable values
(only their names) or secret-looking argument values.

Usage:
    python3 mcp_audit.py fixtures/sample_mcp_config.json
    python3 mcp_audit.py config.json --format json
    python3 mcp_audit.py config.json --output report.md --fail-on high
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from urllib.parse import urlparse, urlunparse

VERSION = "0.1.0-beta"

SECRET_NAME_RE = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL|AUTH|PRIVATE|SESSION|COOKIE)", re.I)
# A flag like --token / --api-key / --password whose value is the NEXT argument.
SECRET_FLAG_RE = re.compile(
    r"^--?[\w.-]*(KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL|AUTH|PRIVATE|SESSION|COOKIE|BEARER)[\w.-]*$", re.I)
AUTH_SCHEME_RE = re.compile(r"\b(Bearer|Basic|Token)\s+\S+", re.I)
URL_RE = re.compile(r"https?://[^\s\"'<>]+", re.I)
PATH_HINT_RE = re.compile(r"(^|[\s:=])((?:/|~/|\./|\.\./|[A-Za-z]:\\)[^\s\"'<>]*)")
BROAD_PATHS = {"/", "~", "~/", "/home", "/users", "/etc", "/var", "c:\\", "c:/"}
SHELL_COMMANDS = {"bash", "sh", "zsh", "fish", "powershell", "pwsh", "cmd", "cmd.exe"}
INTERPRETERS = {"python", "python3", "node", "deno", "bun", "ruby", "perl", "php"}
PACKAGE_RUNNERS = {"npx", "uvx", "pnpm", "yarn", "bunx", "pipx"}

TOOL_HINTS = {
    "filesystem": ("filesystem", "file-system", "server-filesystem"),
    "shell / command execution": ("shell", "terminal", "exec", "commander", "desktop-commander"),
    "browser / web fetch": ("browser", "playwright", "puppeteer", "fetch", "brave-search", "web-search"),
    "database": ("postgres", "sqlite", "mysql", "mongodb", "redis", "database"),
    "cloud / infra": ("aws", "gcp", "azure", "kubernetes", "docker", "terraform"),
    "messaging / email": ("slack", "gmail", "email", "discord", "telegram", "whatsapp"),
    "code hosting": ("github", "gitlab", "bitbucket"),
    "payments": ("stripe", "paypal", "billing"),
}


@dataclass
class Finding:
    severity: str  # low | medium | high | critical
    rule: str
    detail: str
    points: int


@dataclass
class ServerReport:
    name: str
    transport: str
    command: str | None
    args: list[str]
    env_var_names: list[str]
    filesystem_paths: list[str]
    urls: list[str]
    tool_hints: list[str]
    auto_approved_tools: list[str]
    disabled: bool
    score: int
    level: str
    findings: list[Finding] = field(default_factory=list)


def redact_arg(arg: str) -> str:
    """Mask secret-looking values in an argument; keep the shape visible."""
    if "=" in arg:
        key, _, _value = arg.partition("=")
        if SECRET_NAME_RE.search(key):
            return f"{key}=<redacted>"
    if re.match(r"^(sk-|ghp_|github_pat_|xox[baprs]-|AKIA[0-9A-Z]{16})", arg):
        return "<redacted-secret-like-value>"
    if AUTH_SCHEME_RE.search(arg):
        arg = AUTH_SCHEME_RE.sub(lambda m: f"{m.group(1)} <redacted>", arg)
    if URL_RE.search(arg):
        return URL_RE.sub(lambda m: redact_url(m.group(0)), arg)
    return arg


def redact_args(raw_args: list) -> list[str]:
    """Redact every argument, plus the value that follows a secret-named flag
    (``--token abc``, ``--api-key abc``), which redact_arg alone cannot see."""
    out: list[str] = []
    hide_next = False
    for raw in raw_args:
        arg = str(raw)
        if hide_next:
            out.append("<redacted>")
            hide_next = False
            continue
        out.append(redact_arg(arg))
        hide_next = "=" not in arg and bool(SECRET_FLAG_RE.match(arg))
    return out


def redact_url(url: str) -> str:
    try:
        p = urlparse(url)
    except ValueError:
        return "<unparseable-url>"
    netloc = p.hostname or ""
    if p.port:
        netloc += f":{p.port}"
    # Drop userinfo (credentials), query and fragment (may carry tokens).
    return urlunparse((p.scheme, netloc, p.path, "", "", ""))


def extract_urls(texts: list[str]) -> list[str]:
    urls: list[str] = []
    for text in texts:
        for match in URL_RE.findall(text):
            clean = redact_url(match.rstrip(".,);"))
            if clean not in urls:
                urls.append(clean)
    return urls


def extract_paths(args: list[str]) -> list[str]:
    paths: list[str] = []
    for arg in args:
        if URL_RE.search(arg):
            continue
        candidates = [arg] if arg.startswith(("/", "~/", "./", "../")) or re.match(r"^[A-Za-z]:\\", arg) else []
        candidates += [m.group(2) for m in PATH_HINT_RE.finditer(arg)]
        for cand in candidates:
            cand = cand.rstrip(".,);")
            if cand and cand not in paths and not cand.startswith(("/usr/bin/", "/bin/", "/usr/local/bin/")):
                paths.append(cand)
    return paths


def level_for(score: int) -> str:
    if score >= 70:
        return "critical"
    if score >= 45:
        return "high"
    if score >= 20:
        return "medium"
    return "low"


def audit_server(name: str, cfg: object) -> ServerReport:
    if not isinstance(cfg, dict):
        cfg = {"_raw": cfg}
    command = cfg.get("command") if isinstance(cfg.get("command"), str) else None
    raw_args = cfg.get("args") if isinstance(cfg.get("args"), list) else []
    args = redact_args(raw_args)
    env = cfg.get("env") if isinstance(cfg.get("env"), dict) else {}
    env_names = sorted(str(k) for k in env.keys())  # names only, never values
    url_field = cfg.get("url") or cfg.get("serverUrl") or cfg.get("endpoint")
    transport = str(cfg.get("type") or cfg.get("transport") or ("http/sse" if url_field else "stdio"))
    auto = cfg.get("autoApprove") or cfg.get("alwaysAllow") or cfg.get("auto_approve") or []
    auto_tools = [str(x) for x in auto] if isinstance(auto, list) else []
    disabled = bool(cfg.get("disabled", False))

    haystack = " ".join([name, command or "", *args]).lower()
    tool_hints = [label for label, needles in TOOL_HINTS.items() if any(n in haystack for n in needles)]
    urls = extract_urls([str(url_field)] if url_field else []) + [
        u for u in extract_urls(args) if u not in extract_urls([str(url_field)] if url_field else [])
    ]
    paths = extract_paths(args)  # redacted: a secret value never lands in a finding

    findings: list[Finding] = []

    def add(severity: str, rule: str, detail: str, points: int) -> None:
        findings.append(Finding(severity, rule, detail, points))

    base = Path(command).name.lower() if command else ""
    if base in SHELL_COMMANDS:
        add("critical", "shell-command", f"Server launches a shell directly ({base}); it can run arbitrary commands as you.", 40)
    elif base in INTERPRETERS:
        add("high", "interpreter-command", f"Server launches an interpreter ({base}); review the script/args it runs.", 20)
    if base in PACKAGE_RUNNERS:
        add("medium", "package-runner", f"Server is fetched/run via {base}; pin an exact version and verify the package source.", 12)
        if any(a in ("-y", "--yes") for a in args):
            add("medium", "auto-confirm-install", "Package runner auto-confirms installs (-y/--yes) without a prompt.", 8)
        if not any(re.search(r"@\d+\.\d+", a) for a in args):
            add("low", "unpinned-package", "No pinned package version (@x.y.z) found in args; upstream changes flow in silently.", 6)

    for path in paths:
        if path.lower().rstrip("/") in BROAD_PATHS or path in BROAD_PATHS:
            add("critical", "broad-filesystem-path", f"Broad filesystem access: {path} — scope this to one project folder.", 35)
        elif path.startswith(("~", "/home/", "/Users/")):
            add("high", "home-directory-path", f"Path reaches into a home directory: {path}", 18)
        else:
            add("low", "filesystem-path", f"Filesystem path in args: {path}", 4)

    for env_name in env_names:
        if SECRET_NAME_RE.search(env_name):
            add("high", "secret-env-var", f"Receives a secret-looking env var: {env_name} (value not read or shown). Scope/rotate it.", 15)

    for url in urls:
        parsed = urlparse(url)
        host = parsed.hostname or ""
        if parsed.scheme == "http" and host not in ("localhost", "127.0.0.1", "::1"):
            add("high", "cleartext-http", f"Cleartext http endpoint: {url}", 18)
        elif host in ("localhost", "127.0.0.1", "::1"):
            add("low", "local-endpoint", f"Local endpoint: {url} — confirm what else can reach it.", 4)
        else:
            add("medium", "remote-endpoint", f"Remote endpoint: {url} — data sent here leaves this machine.", 10)

    if auto_tools:
        add("high", "auto-approved-tools",
            f"{len(auto_tools)} tool(s) auto-approved without a prompt: {', '.join(auto_tools[:8])}", 20)
    if "shell / command execution" in tool_hints and base not in SHELL_COMMANDS:
        add("high", "shell-tool-hint", "Name/args suggest shell or command-execution tools.", 18)
    if not command and not url_field:
        add("medium", "no-command-or-url", "No command or URL found; config shape not recognized — review manually.", 10)
    if disabled:
        add("low", "disabled", "Server is marked disabled in config.", 0)

    score = min(100, sum(f.points for f in findings))
    if disabled:
        score = min(score, 10)
    findings.sort(key=lambda f: -f.points)
    return ServerReport(
        name=name, transport=transport, command=command, args=args,
        env_var_names=env_names, filesystem_paths=paths, urls=urls,
        tool_hints=tool_hints, auto_approved_tools=auto_tools,
        disabled=disabled, score=score, level=level_for(score), findings=findings,
    )


def load_config(path: Path) -> dict[str, object]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Top-level JSON must be an object.")
    for key in ("mcpServers", "servers", "mcp_servers"):
        if isinstance(data.get(key), dict):
            return data[key]
    # A bare {name: {...}, ...} mapping is also accepted.
    if data and all(isinstance(v, dict) for v in data.values()):
        return data
    raise ValueError('No "mcpServers" object found in config.')


def audit_config(path: Path) -> dict:
    servers = load_config(path)
    reports = [audit_server(name, cfg) for name, cfg in servers.items()]
    reports.sort(key=lambda r: -r.score)
    overall = max((r.score for r in reports), default=0)
    return {
        "tool": "mcp-audit",
        "version": VERSION,
        "source": str(path),
        "note": "Env var values and secret-looking argument values are never read into this report.",
        "server_count": len(reports),
        "overall_score": overall,
        "overall_level": level_for(overall),
        "servers": [asdict(r) for r in reports],
    }


def render_markdown(result: dict) -> str:
    lines = [
        "# MCP config audit",
        "",
        f"- Source: `{result['source']}`",
        f"- Servers: {result['server_count']}",
        f"- Overall risk: **{result['overall_level']}** ({result['overall_score']}/100, highest server score)",
        "- Env var **values** are never shown — names only.",
        "",
        "| Server | Risk | Score | Can touch |",
        "|---|---|---:|---|",
    ]
    for s in result["servers"]:
        touch = ", ".join(s["tool_hints"]) or "unknown"
        lines.append(f"| {s['name']} | {s['level']} | {s['score']} | {touch} |")
    for s in result["servers"]:
        lines += ["", f"## {s['name']} — {s['level']} ({s['score']}/100)", ""]
        lines.append(f"- Transport: `{s['transport']}`" + (" (disabled)" if s["disabled"] else ""))
        if s["command"]:
            lines.append(f"- Command: `{s['command']} {' '.join(s['args'])}`".rstrip())
        if s["filesystem_paths"]:
            lines.append(f"- Filesystem paths: {', '.join('`' + p + '`' for p in s['filesystem_paths'])}")
        if s["urls"]:
            lines.append(f"- URLs: {', '.join(s['urls'])}")
        if s["env_var_names"]:
            lines.append(f"- Env var names (values never shown): {', '.join(s['env_var_names'])}")
        if s["tool_hints"]:
            lines.append(f"- Tool hints: {', '.join(s['tool_hints'])}")
        if s["auto_approved_tools"]:
            lines.append(f"- Auto-approved tools: {', '.join(s['auto_approved_tools'])}")
        if s["findings"]:
            lines += ["", "Findings:"]
            for f in s["findings"]:
                lines.append(f"- **[{f['severity']}] {f['rule']}** (+{f['points']}): {f['detail']}")
        else:
            lines.append("- No findings from the current rule set. That is not a guarantee of safety.")
    lines += ["", "---", "Generated by mcp-audit (beta) by CRIPTOGRAFIA — https://criptografia.app"]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit an MCP server config JSON (local file only).")
    parser.add_argument("config", type=Path, help="Path to MCP config JSON (e.g. claude_desktop_config.json)")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--output", type=Path, help="Write report to this file instead of stdout")
    parser.add_argument("--fail-on", choices=("low", "medium", "high", "critical"),
                        help="Exit 2 if overall level is at or above this level (for CI)")
    parser.add_argument("--version", action="version", version=f"mcp-audit {VERSION}")
    args = parser.parse_args(argv)

    try:
        result = audit_config(args.config)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: cannot audit {args.config}: {exc}", file=sys.stderr)
        return 1

    text = json.dumps(result, indent=2, ensure_ascii=False) + "\n" if args.format == "json" else render_markdown(result)
    if args.output:
        args.output.write_text(text, encoding="utf-8")
        print(f"Wrote {args.output} — overall {result['overall_level']} ({result['overall_score']}/100), "
              f"{result['server_count']} server(s).")
    else:
        sys.stdout.write(text)

    if args.fail_on:
        order = ["low", "medium", "high", "critical"]
        if order.index(result["overall_level"]) >= order.index(args.fail_on):
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
