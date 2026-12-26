---
name: weekly-skill-scout
description: >-
  Scan the last 7 days of local Antigravity conversations (privacy-redacted) to
  identify recurring work domains, search skills.sh, GitHub, and Antigravity
  Marketplace for high-star/high-install skills and plugins, filter out
  already-installed or dead/suspicious repos, and produce a weekly
  recommendation digest without auto-installing anything.
---

# Weekly Skill Scout

Generate a high-signal weekly recommendation digest tailored to what you actually worked on in Antigravity over the past 7 days.

Helper scripts live right next to this file in `scripts/` (i.e. `~/.gemini/config/plugins/weekly-skill-scout/skills/weekly-skill-scout/scripts/` when installed as a plugin, or `<skill-dir>/scripts/` when installed via `npx skills add`). Reports are archived under `~/.gemini/antigravity/scratch/weekly-skill-scout/reports/`.

## Workflow

### 1. Scan the last 7 days of conversations (local & read-only)

```bash
python3 ~/.gemini/config/plugins/weekly-skill-scout/skills/weekly-skill-scout/scripts/scan_weekly_context.py --days 7
```

- Review `conversations` (`title`, `samplePrompts`, `projectId`, `updateTime`) and `installedPlugins`.
- Summarize the week into **3–6 recurring work domains / themes**.
- **Privacy rule**: Never copy private code, filenames, URLs, emails, personal identifiers, or internal project names into external search queries. Distill only generic 1–3 word domain keywords.

### 2. Search community & Marketplace candidates

- Run the search helper with 4–6 generic keywords derived from Step 1:
  ```bash
  python3 ~/.gemini/config/plugins/weekly-skill-scout/skills/weekly-skill-scout/scripts/search_recommendations.py "<kw1>" "<kw2>" "<kw3>" "<kw4>"
  ```
- Also call `search_marketplace` (with `kind: "all"`) for 1–2 top domains that may have official or partner Antigravity plugins not yet installed.

### 3. Filter & evaluate strictly

- Exclude repos where `alreadyInstalled == true` or that duplicate an already-installed plugin without clear superiority.
- Reject repos where `repoExists == false` (confirmed 404 via GitHub `commits.atom` / API) or `lastCommit` is null (dead or taken-down repositories are a supply-chain risk).
- Reject stale repos (no commit in >12 months unless mature standard) and low-signal forks.
- Account for context-window token budget: for large multi-skill bundles, recommend installing with `"disabled": true` by default or extracting only the 1–3 relevant skills.

### 4. Write & deliver the Weekly Digest (Recommend ONLY)

- Save a dated Markdown report to:
  `~/.gemini/antigravity/scratch/weekly-skill-scout/reports/weekly-YYYY-MM-DD.md`
- Present a concise summary in the conversation (matching the user's language) with:
  1. **Active work domains** from the past 7 days
  2. **Curated recommendations** (3–6 items): GitHub stars, `skills.sh` installs, last commit date, why it matches this week's work, overlap with installed plugins, and recommended enablement strategy (`always on` vs `enable on demand`)
  3. **Official / Partner Marketplace matches** (up to 2 strong matches via `<plugin-card catalog-id="<id>"></plugin-card>` on its own line when not installed)
  4. **Never auto-install new plugins** — always wait for the user to choose.

## Guardrails

- Never read or edit `~/.gemini/config/config.json`.
- Never send private user content to external search endpoints.
- Never install plugins automatically during a digest run.
