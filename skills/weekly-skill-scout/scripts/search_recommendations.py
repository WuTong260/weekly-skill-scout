#!/usr/bin/env python3
"""Search skills.sh and verify GitHub stars & commit recency for candidate skills."""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

NS = {"a": "http://www.w3.org/2005/Atom"}
PLUGINS_DIR = os.path.expanduser("~/.gemini/config/plugins")


def parse_github_slug(repo: object) -> str:
    """Extract `owner/repo` from a GitHub URL or manifest dict, preserving dots in repo names."""
    if isinstance(repo, dict):
        repo = repo.get("url") or ""
    raw = str(repo or "").strip()
    m = re.search(r"github\.com[:/]([^/\s]+/[^/#?\s]+)", raw, re.I)
    if not m:
        return ""
    slug = m.group(1).rstrip("/")
    return re.sub(r"\.git$", "", slug, flags=re.I)


def fetch_text(url: str, timeout: int = 12) -> str:
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "weekly-skill-scout/1.1"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            if e.code == 404 or attempt == 2:
                raise
            time.sleep(0.5 * (attempt + 1))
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
            with open(pj, encoding="utf-8") as f:
                info = json.load(f)
            slug = parse_github_slug(info.get("repository"))
            if slug:
                slugs.add(slug.lower())
        except Exception:
            pass
    return slugs


def search_skills_sh(query: str, limit: int) -> list[dict]:
    url = f"https://skills.sh/api/search?q={urllib.parse.quote(query)}&limit={limit}"
    data = json.loads(fetch_text(url))
    return data.get("skills") or []


def format_star_count(n: int) -> str:
    if n >= 1000:
        val = n / 1000.0
        return f"{val:.0f}k" if val >= 10 else f"{val:.1f}k"
    return str(n)


def enrich_github(repo: str) -> dict:
    info: dict[str, object] = {"repo": repo, "stars": None, "lastCommit": None, "repoExists": None}

    # Authoritative existence + recency check via GitHub commits.atom
    try:
        xml_txt = fetch_text(f"https://github.com/{repo}/commits.atom")
        root = ET.fromstring(xml_txt)
        info["repoExists"] = True
        e = root.find("a:entry", NS)
        if e is not None:
            info["lastCommit"] = (e.findtext("a:updated", "", NS) or "")[:10]
    except urllib.error.HTTPError as e:
        if e.code == 404:
            info["repoExists"] = False
            info["stars"] = "repo not found"
            return info
    except Exception:
        pass

    # Primary stars lookup via shields.io (avoids GitHub REST rate limits)
    shields_val = None
    try:
        sd = json.loads(fetch_text(f"https://img.shields.io/github/stars/{repo}.json"))
        shields_val = sd.get("value")
    except Exception:
        pass

    if shields_val and str(shields_val).lower() != "repo not found":
        info["stars"] = shields_val
        if info["repoExists"] is None:
            info["repoExists"] = True
        return info

    # Fallback to GitHub REST API only when shields.io failed or returned ambiguous output
    try:
        gd = json.loads(fetch_text(f"https://api.github.com/repos/{repo}", timeout=8))
        if isinstance(gd.get("stargazers_count"), int):
            info["stars"] = format_star_count(gd["stargazers_count"])
            info["repoExists"] = True
            return info
    except urllib.error.HTTPError as e:
        if e.code == 404:
            info["repoExists"] = False
            info["stars"] = "repo not found"
            return info
    except Exception:
        pass

    if info["repoExists"] is True:
        # commits.atom succeeded so repo is live; do not mislabel as "repo not found"
        info["stars"] = None
    elif shields_val:
        info["stars"] = shields_val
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
        c["repoExists"] = gh["repoExists"]
        c["topSkills"] = sorted(c["topSkills"], key=lambda s: s["installs"], reverse=True)[:5]

    print(json.dumps({"queries": args.queries[:6], "candidates": candidates}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
