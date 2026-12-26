# Weekly Skill Scout

English | [简体中文](./README_CN.md)

An AI agent plugin & skill for **Google Antigravity** (macOS, Windows, Linux; Python 3.9+ stdlib only) that turns your last 7 days of real work into a curated weekly recommendation digest of high-star, heavily installed community skills and plugins.

## What It Does

1. **Local, Privacy-First 7-Day Scan (`skills/weekly-skill-scout/scripts/scan_weekly_context.py`)**
   - Queries Antigravity's local `ConversationService/ListConversations` and `GetAllPlugins` APIs over loopback HTTP (Windows & POSIX path safe, tolerant of pinned/unsorted older conversations).
   - Extracts high-level conversation titles and redacted user-request snippets (stripping URLs, POSIX & Windows user paths, emails, and common secret prefixes including `sk-`, `ghp_`, `github_pat_`, `AKIA`, `glpat-`, `AIza`, `xoxb-`) purely locally.
2. **Community Discovery & Supply-Chain Filtering (`skills/weekly-skill-scout/scripts/search_recommendations.py`)**
   - Takes only generic domain keywords derived from your week (never private code or file paths).
   - Queries `skills.sh` for real install counts, verifies repository liveness via GitHub `commits.atom` (authoritative 404 check) + `shields.io` with GitHub API fallback, preserves dotted repo names (e.g. `owner/next.js`), and excludes already-installed repositories.
3. **Curated Weekly Report (Recommend Only)**
   - Cross-checks Antigravity Marketplace, evaluates token-budget impact and overlap with existing skills, archives `weekly-YYYY-MM-DD.md`, and **never auto-installs new plugins**.

## Installation

### Option 1: Install as an Antigravity Plugin (Recommended)

```bash
git clone https://github.com/WuTong260/weekly-skill-scout.git ~/.gemini/config/plugins/weekly-skill-scout
chmod +x ~/.gemini/config/plugins/weekly-skill-scout/skills/weekly-skill-scout/scripts/*.py
```

### Option 2: Install via `skills.sh` CLI

All helper scripts are bundled directly inside `skills/weekly-skill-scout/scripts/`, so `npx skills add` installs the complete self-contained skill:

```bash
npx skills add WuTong260/weekly-skill-scout
```

## Optional: Run Automatically Every Week (Antigravity Scheduled Automation)

Copy `examples/sidecar.example.json` to `~/.gemini/config/sidecars/weekly-skill-scout/sidecar.json`, replace `/ABSOLUTE/PATH/TO/HOME` with your `$HOME` path and set your IANA timezone in `CRON_TZ=...`, then enable it in Antigravity's **Automations** dashboard.

> **Keeping all weekly digests in one conversation**: `examples/sidecar.example.json` includes Antigravity's built-in `"--reuse-conversation"` flag right after the cron schedule so every weekly run automatically continues the same thread (no manual conversation ID needed). Remove `"--reuse-conversation"` if you prefer a fresh conversation every week, or switch to `agentapi send-message --as-user --model=flash <conversation-id>` to target an existing conversation you already own.

## Companion Plugin

Pair with **[plugin-auto-updater](https://github.com/WuTong260/plugin-auto-updater)** to automatically audit, value-score, security-scan, back up, and update your installed plugins whenever Antigravity updates.

## License

[MIT](./LICENSE)
