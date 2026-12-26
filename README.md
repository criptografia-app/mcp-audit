<p align="center"><img src="assets/banner.svg" alt="mcp-audit — CRIPTOGRAFIA, a Sec/AI-first company" width="100%"></p>

<p align="center">
  <a href="https://criptografia.app"><img src="https://raw.githubusercontent.com/criptografia-app/www.criptografia.app/main/assets/img/logo-turing.png" alt="CRIPTOGRAFIA logo" width="84"></a>
</p>

<h1 align="center">mcp-audit</h1>

<p align="center"><strong>What can your MCP servers actually touch? Find out before your agent does.</strong><br>
Per-server blast radius from your MCP config — filesystem, network, env names, auto-approved tools — scored locally, with no secret values ever printed.</p>

<p align="center"><a href="https://github.com/criptografia-app/mcp-audit/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/criptografia-app/mcp-audit/actions/workflows/ci.yml/badge.svg"></a> <img alt="status: beta · pre-revenue" src="https://img.shields.io/badge/status-beta%20%C2%B7%20pre-revenue-e09040?style=flat-square&labelColor=04060a"> <img alt="version: 0.1.0-beta" src="https://img.shields.io/badge/version-0.1.0--beta-c8a448?style=flat-square&labelColor=04060a"> <img alt="python: 3.10+ stdlib only" src="https://img.shields.io/badge/python-3.10%2B%20stdlib%20only-3776AB?style=flat-square&labelColor=04060a"> <img alt="mode: local · offline" src="https://img.shields.io/badge/mode-local%20%C2%B7%20offline-19f59a?style=flat-square&labelColor=04060a"> <img alt="secrets: names only" src="https://img.shields.io/badge/secrets-names%20only-e5484d?style=flat-square&labelColor=04060a"> <img alt="license: MIT" src="https://img.shields.io/badge/license-MIT-c8a448?style=flat-square&labelColor=04060a"></p>

<p align="center">
  <a href="https://criptografia.app"><strong>criptografia.app</strong></a> ·
  <a href="mailto:marco@criptografia.app">marco@criptografia.app</a> ·
  <a href="https://github.com/criptografia-app">github.com/criptografia-app</a>
</p>

---

> **Status: beta, pre-revenue, building in public.** Built by
> [CRIPTOGRAFIA](https://criptografia.app), a **Sec/AI-first** company —
> security for AI agents and post-quantum migration. No clients, traction, or
> certifications are claimed for this tool. A clean report is **not** a
> guarantee that a server is safe; it only means the current rules found
> nothing. Review findings yourself before trusting a server.

## Why this exists — the stakes

An MCP config looks like plumbing. It is actually a **permission grant**.

Every server you add to Claude Desktop, Cursor, VS Code, or your own agent
harness can be handed, in one JSON block:

- **Filesystem access** — often your whole home directory, because that was
  the example in the README you copied.
- **Network reach** — a remote SSE/HTTP endpoint your data leaves the
  machine for, sometimes over cleartext `http://`.
- **Environment secrets** — a GitHub token, an API key, a database password,
  passed by name in `env` and inherited by whatever code the server runs.
- **Shell and auto-approval** — a `bash -c` command, or `autoApprove` /
  `alwaysAllow` tools that run **without asking you first**.

Then a prompt injection, a compromised package update, or one over-eager
agent turn spends that grant. The config file rarely makes the blast radius
obvious — `npx -y some-package` does not *look* like "download and run
unpinned code, auto-confirmed, with my token, against my home folder."

**mcp-audit makes the grant explicit, per server, in seconds** — locally,
offline, without connecting to any server, and without ever printing a
secret value. One over-privileged server is enough to ruin your day, so the
overall score is the **highest** server score, not an average that hides it.

## What it does

| Capability | What you get |
|---|---|
| 🗺️ **Blast-radius map** | Per server: transport, command + args (redacted), filesystem paths, URLs, env var **names**, auto-approved tools, and tool hints (filesystem, shell, browser, database, cloud, messaging, code hosting, payments) |
| 🎯 **Named risk rules** | 14 rules with severity + points — `shell-command`, `broad-filesystem-path`, `home-directory-path`, `secret-env-var`, `cleartext-http`, `auto-approved-tools`, `unpinned-package`, `auto-confirm-install`, and more. No vibes, every point is explained |
| 📊 **0–100 score** | Per server, capped at 100 → `low` (<20) · `medium` (20–44) · `high` (45–69) · `critical` (70+). Overall = worst server |
| 🔐 **Secret-safe by design** | Env values are never read into the report — names only. Secret-looking args (`TOKEN=…`, `sk-…`, `ghp_…`, `AKIA…`) and URL credentials/query strings are redacted |
| 🚦 **CI gate** | `--fail-on high` exits `2` when overall risk is at/above your threshold, so a risky config fails the build |
| 📄 **Markdown or JSON** | Human report for review, JSON for tooling; write to a file with `--output` |
| 🧩 **Config-shape tolerant** | `mcpServers`, `servers`, `mcp_servers`, or a bare `{name: {...}}` mapping; stdio and http/sse transports; `url` / `serverUrl` / `endpoint`; `autoApprove` / `alwaysAllow` / `auto_approve`; disabled servers capped at 10 |
| 🪶 **Zero dependencies** | Python 3.10+ stdlib only. No install, no network, no telemetry |

## Quickstart (< 30 seconds)

Requires Python 3.10+. Nothing to install.

```bash
git clone https://github.com/criptografia-app/mcp-audit.git
cd mcp-audit

# 1. Demo on the bundled FAKE fixture (invented values, no real keys)
python3 mcp_audit.py fixtures/sample_mcp_config.json

# 2. Audit your own config (Claude Desktop / Cursor / VS Code / your harness)
python3 mcp_audit.py ~/path/to/claude_desktop_config.json

# 3. Gate CI on it
python3 mcp_audit.py config.json --fail-on high   # exit 2 if high or worse
```

That's it. If step 1 prints a table, you're running.

## Example output (real)

Verbatim output of `python3 mcp_audit.py fixtures/sample_mcp_config.json`
(full report: [`example-report.md`](example-report.md)):

```text
# MCP config audit

- Source: `fixtures/sample_mcp_config.json`
- Servers: 5
- Overall risk: **high** (60/100, highest server score)
- Env var **values** are never shown — names only.

| Server | Risk | Score | Can touch |
|---|---|---:|---|
| shell-helper | high | 60 | shell / command execution |
| filesystem-home | medium | 44 | filesystem |
| github | medium | 35 | code hosting |
| remote-notes | medium | 33 | unknown |
| local-docs | low | 16 | unknown |

## shell-helper — high (60/100)

- Transport: `stdio`
- Command: `bash -c run-my-shell-server --port 9000`
- Tool hints: shell / command execution
- Auto-approved tools: run_command, read_file

Findings:
- **[critical] shell-command** (+40): Server launches a shell directly (bash); it can run arbitrary commands as you.
- **[high] auto-approved-tools** (+20): 2 tool(s) auto-approved without a prompt: run_command, read_file

## filesystem-home — medium (44/100)

- Transport: `stdio`
- Command: `npx -y @modelcontextprotocol/server-filesystem /Users/example`
- Filesystem paths: `/Users/example`
- Tool hints: filesystem

Findings:
- **[high] home-directory-path** (+18): Path reaches into a home directory: /Users/example
- **[medium] package-runner** (+12): Server is fetched/run via npx; pin an exact version and verify the package source.
- **[medium] auto-confirm-install** (+8): Package runner auto-confirms installs (-y/--yes) without a prompt.
- **[low] unpinned-package** (+6): No pinned package version (@x.y.z) found in args; upstream changes flow in silently.
```

The same run also flags `github` (35 — a `GITHUB_PERSONAL_ACCESS_TOKEN`
handed to `npx -y`, name shown, value never read) and `remote-notes`
(33 — cleartext `http://` endpoint + `NOTES_API_KEY`). The bundled
`fixtures/clean_mcp_config.json` (pinned package, one project folder, no
secrets) scores **low, 16/100** — that is what "scoped" looks like.

## How it works

```mermaid
flowchart LR
    A["MCP config JSON<br/>(local file)"] --> B["Parse servers<br/>mcpServers / servers / bare map"]
    B --> C["Extract blast radius<br/>paths · URLs · env names · auto-approve"]
    C --> D["Apply 14 named rules<br/>severity + points"]
    D --> E["Score 0–100 per server<br/>overall = worst server"]
    E --> F["Report<br/>Markdown / JSON"]
    F --> G{"--fail-on<br/>threshold hit?"}
    G -- "yes" --> H["exit 2<br/>CI gate fails"]
    G -- "no" --> I["exit 0<br/>trust decision, with evidence"]
    style A fill:#04060a,stroke:#F7C948,color:#f5efe0
    style C fill:#0e0c07,stroke:#5d7bff,color:#f5efe0
    style D fill:#0e0c07,stroke:#e5484d,color:#f5efe0
    style H fill:#04060a,stroke:#e5484d,color:#f5efe0
    style I fill:#04060a,stroke:#19f59a,color:#f5efe0
```

It reads **only the config file**. It never connects to, launches, or probes
the servers it describes — so auditing an untrusted config does not execute
it. Scores are a triage aid, not a certification.

### The rule set (from the code)

| Rule | Severity | Points | Fires when |
|---|---|---:|---|
| `shell-command` | critical | +40 | Command is `bash`/`sh`/`zsh`/`fish`/`powershell`/`pwsh`/`cmd` |
| `broad-filesystem-path` | critical | +35 | Path is `/`, `~`, `/home`, `/Users`, `/etc`, `/var`, `C:\` … |
| `interpreter-command` | high | +20 | Command is `python`/`node`/`deno`/`bun`/`ruby`/`perl`/`php` |
| `auto-approved-tools` | high | +20 | `autoApprove`/`alwaysAllow` lists tools that skip the prompt |
| `home-directory-path` | high | +18 | Path reaches into `~`, `/home/…`, or `/Users/…` |
| `cleartext-http` | high | +18 | Non-localhost `http://` endpoint |
| `shell-tool-hint` | high | +18 | Name/args suggest shell/command-execution tools |
| `secret-env-var` | high | +15 | Env var name matches `KEY`/`TOKEN`/`SECRET`/`PASSWORD`/`AUTH`… (name only) |
| `package-runner` | medium | +12 | Server fetched/run via `npx`/`uvx`/`pnpm`/`yarn`/`bunx`/`pipx` |
| `remote-endpoint` | medium | +10 | Remote https endpoint — data leaves this machine |
| `no-command-or-url` | medium | +10 | Config shape not recognized — review manually |
| `auto-confirm-install` | medium | +8 | Runner auto-confirms installs (`-y` / `--yes`) |
| `unpinned-package` | low | +6 | No pinned `@x.y.z` version in args |
| `filesystem-path` / `local-endpoint` | low | +4 | Scoped path / localhost endpoint — confirm reachability |

## Configuration / flags

No config file, no environment variables. One positional argument, four flags:

| Argument | Default | What it does |
|---|---|---|
| `config` (positional, required) | — | Path to MCP config JSON, e.g. `claude_desktop_config.json` |
| `--format {markdown,json}` | `markdown` | Report format. JSON includes tool, version, overall score/level, and per-server findings |
| `--output OUTPUT` | stdout | Write the report to a file; prints a one-line summary (`Wrote … — overall high (60/100), 5 server(s).`) |
| `--fail-on {low,medium,high,critical}` | off | Exit `2` if overall level is at or above this level (for CI) |
| `--version` | — | Print `mcp-audit 0.1.0-beta` and exit |
| `-h`, `--help` | — | Usage |

Exit codes: `0` = audited (and below any `--fail-on` threshold) ·
`1` = config unreadable / not valid MCP JSON · `2` = `--fail-on` threshold hit.

```bash
python3 mcp_audit.py config.json --format json
python3 mcp_audit.py config.json --output report.md --fail-on high
python3 -m unittest discover -s tests -v   # 9 tests, stdlib unittest
```

## Roadmap

- [ ] More config dialects (per-client quirks) and `env` indirection hints
- [ ] Allow-list / baseline file so CI gates on *new* risk, not known risk
- [ ] SARIF output for code-scanning dashboards
- [ ] Rule packs: stricter enterprise profile, permissive solo-dev profile
- [ ] Optional live tool-list inspection — only behind an explicit flag, never by default

Roadmap items are intentions, not promises or dates. Beta means the rule set
and scoring will change as we learn; pin the version you gate CI on.

## Research alignment — Anthropic `crypto-notes`

In December 2026 Anthropic published
[`crypto-notes`](https://github.com/anthropics/crypto-notes), a public set of
cryptography research notes (rough, unpolished, CC0/MIT). We track it because
it works on exactly the problems CRIPTOGRAFIA builds for: post-quantum
signatures, threshold signing, and what happens to custody when the
cryptography changes underneath it.

**Honest framing:** the constructions below are *research we align our
roadmap with* — they are **not implemented in this tool today**, and nothing
here is an endorsement by Anthropic. Where a note maps to something this
tool already does, we say so; where it is future work, we say that too.

mcp-audit maps the blast radius of every MCP server in your config —
filesystem, network, env names, auto-approved tools — locally and offline.
The `crypto-notes` alignment is about what an audit should become:

- [000007 — ML-DSA with a security proof on the machine code](https://github.com/anthropics/crypto-notes/blob/main/notes/000007-verified-ml-dsa/README.md)
  — if audit reports and server identities are signed so a team can prove
  *which* config was approved and *when*, the signature scheme should be
  standard FIPS 204 with a machine-checked implementation, not a bespoke
  scheme. Signed audit reports are roadmap, **not implemented today**.
- [000005 — PQ VOPRF](https://github.com/anthropics/crypto-notes/blob/main/notes/000005-pq-voprf/README.md) — oblivious lookup: checking a
  server/package against a known-bad list without revealing your whole
  config to whoever runs the list. That is the privacy shape a future
  reputation check for MCP servers would need; today mcp-audit is fully
  offline and queries nothing.

What is true today: local, offline scoring with named rules; secret
values are never printed and nothing leaves the machine. No signing, no
network lookups, no post-quantum cryptography in the tool itself.

## FAQ

**Does it connect to my MCP servers or run them?**
No. It parses the JSON file locally and nothing else. Auditing an untrusted
config cannot execute it.

**Will it print my API keys?**
No. Env var **values** are never read into the report — only names.
Secret-looking argument values and URL credentials/query strings are
redacted before printing.

**My server scored low. Am I safe?**
Not proven. Low means these 14 rules found little in the *config*. It says
nothing about the server code itself, its dependencies, or what its tools do
at runtime. Treat the score as triage: fix the highs first, then review.

**Why is overall the worst server, not an average?**
Because an attacker needs one over-privileged server, not all of them. An
average would let four tidy servers hide one shell with auto-approval.

**Which clients' configs work?**
Any JSON with `mcpServers` (Claude Desktop style), `servers`, `mcp_servers`,
or a bare name→config mapping — stdio (`command`/`args`/`env`) and remote
(`url`/`serverUrl`/`endpoint`, http/sse) shapes are both understood.

**Can I use it in CI / commercially?**
Yes — MIT licensed, stdlib-only, exit codes designed for gating. Keep the
license notice.

## Work with CRIPTOGRAFIA

> **MCP audit report for your stack — US$299/report starting point.**
> We audit your MCP/agent configuration end to end, rank the blast radius,
> and hand you a fix-first report you can act on the same day. Talk to us
> about scope before assuming a price.

**CRIPTOGRAFIA is a Sec/AI-first company** — security for AI agents and
post-quantum migration. Cryptography is our wedge, inside the security budget.

|  |  |
|---|---|
| 🌐 Site | [criptografia.app](https://criptografia.app) |
| ✉️ Email | [marco@criptografia.app](mailto:marco@criptografia.app) |
| 🔎 Diagnosis | PQC / agent-security diagnosis from **US$400** |
| 🧾 This tool, done for you | MCP audit report from **US$299/report** |

## The Sec/AI-first family

Ten open tools, one thesis: **agents need security engineering, not hope.**

| Repo | What it does |
|---|---|
| [pqc-scan](https://github.com/criptografia-app/pqc-scan) | PQC inventory Action |
| [agent-guardrails](https://github.com/criptografia-app/agent-guardrails) | agent/MCP config scan |
| [mcp-audit](https://github.com/criptografia-app/mcp-audit) | MCP blast-radius audit ← **you are here** |
| [agent-pentest](https://github.com/criptografia-app/agent-pentest) | authorized agent pentest |
| [token-usage](https://github.com/criptografia-app/token-usage) | LLM cost + budget gate |
| [prompt-injection-suite](https://github.com/criptografia-app/prompt-injection-suite) | injection test suite |
| [private-desk-lite](https://github.com/criptografia-app/private-desk-lite) | fail-closed policy engine |
| [pqc-roadmap](https://github.com/criptografia-app/pqc-roadmap) | PQC migration roadmap |
| [secops-panel](https://github.com/criptografia-app/secops-panel) | SecOps dashboard demo |
| [genesis-card-kit](https://github.com/criptografia-app/genesis-card-kit) | cold-storage onboarding |

## Honest status

Beta (`0.1.0-beta`), pre-revenue, building in public. No clients or traction
claimed, no certifications claimed. Findings are leads for human review —
not a guarantee of safety and not a compliance certificate. Fixtures use
fake, invented values only.

## License

MIT — see [LICENSE](LICENSE).

<p align="center">
  <a href="https://criptografia.app"><img src="https://raw.githubusercontent.com/criptografia-app/www.criptografia.app/main/assets/img/logo-turing.png" alt="CRIPTOGRAFIA" width="44"></a><br>
  <sub><strong>CRIPTOGRAFIA</strong> · Sec/AI-first · security that can't lose your sats</sub>
</p>
