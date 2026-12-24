#!/usr/bin/env python3
"""Search skills.sh and verify GitHub stars & commit recency for candidate skills."""
import argparse
import concurrent.futures
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

NS = {"a": "http://www.w3.org/2005/Atom"}
PLUGINS_DIR = os.path.expanduser("~/.gemini/config/plugins")


def fetch_text(url: str, timeout: int = 12) -> str:
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "weekly-skill-scout/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", errors="replace")
        except Exception:
            if attempt == 2:
                raise
            time.sleep(0.5 * (attempt + 1))
    return ""


def installed_repo_slugs() -> set[str]:
    slugs = set()
    if not os.path.isdir(PLUGINS_DIR):
        return slugs
    for d in os.listdir(PLUGINS_DIR):
        pj = os.path.join(PLUGINS_DIR, d, "plugin.json")
        if not os.path.isfile(pj):
            continue
        try:
            info = json.load(open(pj, encoding="utf-8"))
            repo = info.get("repository") or ""
            if isinstance(repo, dict):
                repo = repo.get("url") or ""
            m = re.search(r"github\.com/([^/]+/[^/.]+)", str(repo), re.I)
            if m:
                slugs.add(m.group(1).lower())
        except Exception:
            pass
    return slugs


def search_skills_sh(query: str, limit: int) -> list[dict]:
    url = f"https://skills.sh/api/search?q={urllib.parse.quote(query)}&limit={limit}"
    data = json.loads(fetch_text(url))
    return data.get("skills") or []


def enrich_github(repo: str) -> dict:
    info = {"repo": repo, "stars": None, "lastCommit": None}
    try:
        sd = json.loads(fetch_text(f"https://img.shields.io/github/stars/{repo}.json"))
        info["stars"] = sd.get("value")
    except Exception:
        pass
    try:
        xml_txt = fetch_text(f"https://github.com/{repo}/commits.atom")
        root = ET.fromstring(xml_txt)
        e = root.find("a:entry", NS)
        if e is not None:
            info["lastCommit"] = (e.findtext("a:updated", "", NS) or "")[:10]
    except Exception:
        pass
    return info


def main() -> int:
    ap = argparse.ArgumentParser(description="Search skills.sh and enrich with GitHub stars/recency.")
    ap.add_argument("queries", nargs="+", help="Generic workflow keywords (no private info)")
    ap.add_argument("--limit", type=int, default=8, help="Max hits per keyword")
    ap.add_argument("--min-installs", type=int, default=200, help="Minimum skills.sh installs")
    args = ap.parse_args()

    existing = installed_repo_slugs()
    by_repo: dict[str, dict] = {}
    for q in args.queries[:6]:
        try:
            hits = search_skills_sh(q, args.limit)
        except Exception as e:
            print(f"WARN skills.sh({q}): {e}", file=sys.stderr)
            continue
        for h in hits:
            src = (h.get("source") or "").strip()
            installs = int(h.get("installs") or 0)
            if installs < args.min_installs:
                continue
            if not re.match(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$", src):
                continue
            key = src.lower()
            entry = by_repo.setdefault(
                key,
                {
                    "source": src,
                    "alreadyInstalled": key in existing,
                    "matchedQueries": [],
                    "topSkills": [],
                    "maxInstalls": 0,
                },
            )
            if q not in entry["matchedQueries"]:
                entry["matchedQueries"].append(q)
            entry["maxInstalls"] = max(entry["maxInstalls"], installs)
            sk = {"id": h.get("skillId"), "installs": installs}
            if sk not in entry["topSkills"]:
                entry["topSkills"].append(sk)

    candidates = sorted(by_repo.values(), key=lambda x: x["maxInstalls"], reverse=True)[:14]
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
        enriched = list(ex.map(lambda c: enrich_github(c["source"]), candidates))
    for c, gh in zip(candidates, enriched):
        c["githubStars"] = gh["stars"]
        c["lastCommit"] = gh["lastCommit"]
        c["topSkills"] = sorted(c["topSkills"], key=lambda s: s["installs"], reverse=True)[:5]

    print(json.dumps({"queries": args.queries[:6], "candidates": candidates}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
