<p align="center"><img src="assets/banner.svg" alt="mcp-audit — CRIPTOGRAFIA, a Sec/AI-first company" width="100%"></p>

<p align="center">
  <a href="https://criptografia.app"><img src="https://raw.githubusercontent.com/criptografia-app/www.criptografia.app/main/assets/img/logo-turing.png" alt="CRIPTOGRAFIA logo" width="84"></a>
</p>

<h1 align="center">mcp-audit</h1>

<p align="center"><strong>What can your MCP servers actually touch?</strong><br>
Per-server blast radius from your MCP config: filesystem, network, env names, auto-approved tools — scored, locally, no secret values printed.</p>

<p align="center"><img alt="status: beta · pre-revenue" src="https://img.shields.io/badge/status-beta%20%C2%B7%20pre-revenue-e09040?style=flat-square&labelColor=04060a"> <img alt="python: 3.10+ stdlib" src="https://img.shields.io/badge/python-3.10%2B%20stdlib-3776AB?style=flat-square&labelColor=04060a"> <img alt="mode: local · offline" src="https://img.shields.io/badge/mode-local%20%C2%B7%20offline-19f59a?style=flat-square&labelColor=04060a"> <img alt="secrets: names only" src="https://img.shields.io/badge/secrets-names%20only-e5484d?style=flat-square&labelColor=04060a"> <img alt="license: MIT" src="https://img.shields.io/badge/license-MIT-c8a448?style=flat-square&labelColor=04060a"></p>

<p align="center">
  <a href="https://criptografia.app"><strong>criptografia.app</strong></a> ·
  <a href="mailto:marco@criptografia.app">marco@criptografia.app</a> ·
  <a href="https://github.com/criptografia-app">github.com/criptografia-app</a>
</p>

---

## Why this exists

|  |  |
|---|---|
| **Blast radius** | paths · URLs · command/args per server |
| **Risk score** | 0–100 with named rules, not vibes |
| **Secret hygiene** | env var names only — never values |
| **CI gate** | exit 2 when risk is high or worse |

```mermaid
flowchart LR
    A["MCP config JSON"] --> B["mcp-audit"] --> C["Per-server risk"] --> D["Report MD / JSON"] --> E["Trust decision"]
    style A fill:#04060a,stroke:#F7C948,color:#f5efe0
    style C fill:#0e0c07,stroke:#5d7bff,color:#f5efe0
    style E fill:#04060a,stroke:#19f59a,color:#f5efe0
```


**What can your MCP servers actually touch?** A small, stdlib-only Python CLI
that reads an MCP server config JSON (`mcpServers`) and reports, per server:
filesystem paths, network URLs, env var **names** (never values),
command/args, auto-approved tools, and tool hints — with a risk score and a
Markdown or JSON report.

> **Status: beta, pre-revenue.** Built by [CRIPTOGRAFIA](https://criptografia.app)
> as an open defensive tool. No clients or traction are claimed for it, and a
> clean report is not a guarantee that a server is safe — it only means the
> current rules found nothing. Review findings yourself before trusting a server.

## The problem

MCP configs quietly grant real power: a filesystem server pointed at your
home directory, a shell server with auto-approved tools, a GitHub token handed
to an unpinned `npx -y` package, a cleartext `http://` endpoint. The config
file rarely makes that blast radius obvious. mcp-audit makes it explicit,
locally, without connecting to any server and without printing secret values.

## Quickstart

Requires Python 3.10+. No dependencies.

```bash
# Demo on the bundled FAKE fixture (invented values, no real keys)
python3 mcp_audit.py fixtures/sample_mcp_config.json

# Your own config (e.g. Claude Desktop / Cursor / VS Code MCP config)
python3 mcp_audit.py ~/path/to/claude_desktop_config.json

# JSON for tooling, or write a report file
python3 mcp_audit.py config.json --format json
python3 mcp_audit.py config.json --output report.md

# CI gate: exit 2 if overall risk is high or worse
python3 mcp_audit.py config.json --fail-on high

# Tests
python3 -m unittest discover -s tests -v
```

## Example output

From `fixtures/sample_mcp_config.json` (full report: `example-report.md`):

```text
| Server | Risk | Score | Can touch |
|---|---|---:|---|
| shell-helper | high | 60 | shell / command execution |
| filesystem-home | medium | 44 | filesystem |
| github | medium | 35 | code hosting |
| remote-notes | medium | 33 | unknown |
| local-docs | low | 16 | unknown |
```

Findings include rules like `shell-command` (launches bash directly),
`home-directory-path`, `secret-env-var` (name only), `cleartext-http`,
`auto-approved-tools`, `unpinned-package`, and `auto-confirm-install` (`-y`).

## How scoring works

Each finding adds points; a server's score is capped at 100 and mapped to
low (<20), medium (20–44), high (45–69), or critical (70+). The overall
score is the highest server score — one over-privileged server is enough.
Scores are a triage aid, not a certification.

Safety properties:

- Local file only; never connects to the servers it describes.
- Env var values are never read into the report; secret-looking argument
  values and URL credentials/query strings are redacted.
- Fixtures use fake, invented values only.

---

## Work with CRIPTOGRAFIA

> **MCP audit report for your stack — **US$299/report** starting point, talk to us.**

**CRIPTOGRAFIA is a Sec/AI-first company** — security for AI agents and
post-quantum migration. Cryptography is our wedge, inside the security budget.

|  |  |
|---|---|
| 🌐 Site | [criptografia.app](https://criptografia.app) |
| ✉️ Email | [marco@criptografia.app](mailto:marco@criptografia.app) |
| 🔎 Diagnosis | PQC / agent-security diagnosis from **US$400** |

## The Sec/AI-first family

| Repo | What it does |
|---|---|
| [pqc-scan](https://github.com/criptografia-app/pqc-scan) | PQC inventory Action |
| [agent-guardrails](https://github.com/criptografia-app/agent-guardrails) | agent/MCP config scan |
| [mcp-audit](https://github.com/criptografia-app/mcp-audit) | MCP blast-radius audit | ← **you are here**
| [agent-pentest](https://github.com/criptografia-app/agent-pentest) | authorized agent pentest |
| [token-usage](https://github.com/criptografia-app/token-usage) | LLM cost + budget gate |
| [prompt-injection-suite](https://github.com/criptografia-app/prompt-injection-suite) | injection test suite |
| [private-desk-lite](https://github.com/criptografia-app/private-desk-lite) | fail-closed policy engine |
| [pqc-roadmap](https://github.com/criptografia-app/pqc-roadmap) | PQC migration roadmap |
| [secops-panel](https://github.com/criptografia-app/secops-panel) | SecOps dashboard demo |
| [genesis-card-kit](https://github.com/criptografia-app/genesis-card-kit) | cold-storage onboarding |

## Honest status

Beta, pre-revenue, building in public. No clients or traction claimed, no
certifications claimed. Findings are leads for human review — not a guarantee
of safety and not a compliance certificate.

## License

MIT — see [LICENSE](LICENSE).

<p align="center">
  <a href="https://criptografia.app"><img src="https://raw.githubusercontent.com/criptografia-app/www.criptografia.app/main/assets/img/logo-turing.png" alt="CRIPTOGRAFIA" width="44"></a><br>
  <sub><strong>CRIPTOGRAFIA</strong> · Sec/AI-first · security that can't lose your sats</sub>
</p>
