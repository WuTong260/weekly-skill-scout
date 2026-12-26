#!/usr/bin/env python3
"""Scan the last N days of Antigravity conversations and installed plugins.

Outputs anonymized high-level workflow signals (titles, summaries, short
redacted user-request snippets, active projects, and installed plugins/skills)
so an AI agent can derive generic community search keywords without leaking
private code, file paths, or credentials.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.request

LS_ADDR = os.environ.get("ANTIGRAVITY_LS_ADDRESS") or "localhost:5387"
CSRF = os.environ.get("ANTIGRAVITY_CSRF_TOKEN", "")
BRAIN_DIR = os.path.expanduser("~/.gemini/antigravity/brain")

REDACT_PATTERNS = [
    (re.compile(r"https?://\S+"), "<URL>"),
    (re.compile(r"(?:/Users/|/home/|[A-Za-z]:\\{1,2}Users\\{1,2})[^\s\"'<>]+", re.I), "<PATH>"),
    (re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "<EMAIL>"),
    (
        re.compile(
            r"\b(?:sk-[A-Za-z0-9_-]{12,}|ghp_[A-Za-z0-9]{12,}|gho_[A-Za-z0-9]{12,}|github_pat_[A-Za-z0-9_]{12,}|AIza[A-Za-z0-9_-]{12,}|xox[bp]-[A-Za-z0-9-]{12,}|AKIA[0-9A-Z]{16}|glpat-[A-Za-z0-9_-]{12,})\b"
        ),
        "<SECRET>",
    ),
]


def path_basename(path: str) -> str:
    """Extract the final directory/file segment across both POSIX and Windows paths."""
    cleaned = (path or "").rstrip("/\\")
    if not cleaned:
        return ""
    return re.split(r"[/\\]", cleaned)[-1]


def redact(text: str, limit: int = 180) -> str:
    s = re.sub(r"\s+", " ", (text or "")).strip()
    for pat, repl in REDACT_PATTERNS:
        s = pat.sub(repl, s)
    return s[:limit]


def post_json(path: str, payload: dict, extra_headers: dict | None = None) -> dict:
    headers = {"Content-Type": "application/json"}
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(
        f"http://{LS_ADDR}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def list_recent_conversations(days: int) -> list[dict]:
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    convs = []
    page_token = ""
    for _ in range(5):
        body = {"pageSize": 50, "includeArchived": False}
        if page_token:
            body["pageToken"] = page_token
        data = post_json(
            "/product.v1.ConversationService/ListConversations",
            body,
            {
                "Connect-Protocol-Version": "1",
                "x-antigravity-csrf-token": CSRF,
            },
        )
        batch = data.get("conversations", [])
        if not batch:
            break
        page_has_recent = False
        for c in batch:
            state = c.get("state") or {}
            meta = c.get("metadata") or {}
            ann = c.get("annotations") or {}
            ts_str = state.get("updateTime") or meta.get("createTime") or ""
            try:
                ts = dt.datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
            except Exception:
                continue
            if ts < cutoff:
                continue
            page_has_recent = True
            convs.append(
                {
                    "id": c.get("id", ""),
                    "title": redact(ann.get("title") or state.get("summary") or "", 120),
                    "projectId": meta.get("projectId") or "",
                    "tags": ann.get("tags") or meta.get("tags") or [],
                    "updateTime": ts_str[:19],
                }
            )
        if not page_has_recent:
            break
        page_token = data.get("nextPageToken") or ""
        if not page_token:
            break
    return convs


def extract_user_prompts(conv_id: str, max_items: int = 3) -> list[str]:
    path = os.path.join(BRAIN_DIR, conv_id, ".system_generated", "logs", "transcript.jsonl")
    if not os.path.isfile(path):
        return []
    prompts = []
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                if len(prompts) >= max_items:
                    break
                if "<USER_REQUEST>" not in line:
                    continue
                try:
                    obj = json.loads(line)
                except Exception:
                    continue
                raw = json.dumps(obj, ensure_ascii=False)
                for m in re.finditer(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", raw, re.S):
                    txt = m.group(1).replace("\\n", " ").strip()
                    if txt and len(txt) > 3:
                        prompts.append(redact(txt, 140))
                        if len(prompts) >= max_items:
                            break
    except Exception:
        return []
    return prompts


def get_installed_plugins() -> list[dict]:
    data = post_json(
        "/exa.language_server_pb.LanguageServerService/GetAllPlugins",
        {},
        {"x-codeium-csrf-token": CSRF},
    )
    out = []
    for p in data.get("plugins") or []:
        path = p.get("path") or ""
        out.append(
            {
                "name": p.get("name"),
                "dir": path_basename(path) if path else "",
                "version": p.get("version"),
                "disabled": bool(p.get("disabled")),
                "isBuiltin": bool(p.get("isBuiltin")),
                "skills": [s.get("name") for s in (p.get("skills") or []) if s.get("name")],
            }
        )
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Scan recent Antigravity conversations and installed plugins.")
    ap.add_argument("--days", type=int, default=7, help="Lookback window in days (default: 7)")
    ap.add_argument("--max-convs", type=int, default=35, help="Maximum conversations to include")
    args = ap.parse_args()

    result = {
        "scannedAt": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "windowDays": args.days,
        "conversations": [],
        "installedPlugins": [],
        "errors": [],
    }
    try:
        convs = list_recent_conversations(args.days)[: args.max_convs]
        for c in convs:
            c["samplePrompts"] = extract_user_prompts(c["id"], max_items=3)
            c.pop("id", None)
        result["conversations"] = convs
    except Exception as e:
        result["errors"].append(f"ListConversations: {e}")

    try:
        result["installedPlugins"] = get_installed_plugins()
    except Exception as e:
        result["errors"].append(f"GetAllPlugins: {e}")

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
