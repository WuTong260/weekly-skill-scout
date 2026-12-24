# Weekly Skill Scout

English | [简体中文](./README_CN.md)

An AI agent plugin & skill for **Google Antigravity** (and Agent Skills–compatible clients) that turns your last 7 days of real work into a curated weekly recommendation digest of high-star, heavily installed community skills and plugins.

## What It Does

1. **Local, Privacy-First 7-Day Scan (`scripts/scan_weekly_context.py`)**
   - Queries Antigravity's local `ConversationService/ListConversations` and `GetAllPlugins` APIs over loopback HTTP.
   - Extracts high-level conversation titles and redacted user-request snippets (stripping URLs, home paths, emails, and secret-like tokens) purely locally.
2. **Community Discovery & Supply-Chain Filtering (`scripts/search_recommendations.py`)**
   - Takes only generic domain keywords derived from your week (never private code or file paths).
   - Queries `skills.sh` for real install counts, verifies GitHub star counts and commit recency, excludes already-installed repositories, and flags dead/removed repos (`repo not found`).
3. **Curated Weekly Report (Recommend Only)**
   - Cross-checks Antigravity Marketplace, evaluates token-budget impact and overlap with existing skills, archives `weekly-YYYY-MM-DD.md`, and **never auto-installs new plugins**.

## Installation

### Option 1: Install as an Antigravity Plugin (Recommended)

```bash
git clone https://github.com/WuTong260/weekly-skill-scout.git ~/.gemini/config/plugins/weekly-skill-scout
chmod +x ~/.gemini/config/plugins/weekly-skill-scout/scripts/*.py
```

### Option 2: Install via `skills.sh` CLI

```bash
npx skills add WuTong260/weekly-skill-scout
```

## Optional: Run Automatically Every Week (Antigravity Scheduled Automation)

Copy `examples/sidecar.example.json` to `~/.gemini/config/sidecars/weekly-skill-scout/sidecar.json`, replace `/ABSOLUTE/PATH/TO/HOME` with your `$HOME` path and set your IANA timezone in `CRON_TZ=...`, then enable it in Antigravity's **Automations** dashboard.

> **Tip**: Want every weekly digest appended to one pinned conversation instead of opening a new chat? Replace `"new-conversation", "--model=flash", "--"` with `"send-message", "--as-user", "--model=flash", "<your-conversation-id>"`.

## Companion Plugin

Pair with **[plugin-auto-updater](https://github.com/WuTong260/plugin-auto-updater)** to automatically audit, value-score, security-scan, back up, and update your installed plugins whenever Antigravity updates.

## License

[MIT](./LICENSE)
