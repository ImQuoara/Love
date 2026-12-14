#!/usr/bin/env python3
"""QUOARA Maze: read-only opportunity discovery and buyer-review report.

Standard-library only. No account credentials, outgoing messages or purchases.
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import json
from pathlib import Path
import re
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

MAX_FEED_BYTES = 1_500_000
BUYER_SIGNALS = ("hiring", "seeking", "looking for", "wanted", "need a", "freelance", "contract", "vacancy", "recruit", "job opening", "apply for", "open position", "editor role")
VIDEO_SIGNALS = ("video edit", "video produc", "reels", "short-form", "short form", "tiktok", "ai video", "motion graphics", "youtube shorts")
STRONG_FIT = ("capcut", "ai video", "short-form", "reels", "tiktok", "youtube shorts")


def feed_url(query: str) -> str:
    return "https://news.google.com/rss/search?" + urlencode({"q": query, "hl": "en-CA", "gl": "CA", "ceid": "CA:en"})


def parse_date(value: str) -> datetime | None:
    try:
        result = parsedate_to_datetime(value)
        return result.replace(tzinfo=timezone.utc) if result.tzinfo is None else result.astimezone(timezone.utc)
    except (TypeError, ValueError, IndexError):
        return None


def parse_feed(raw: bytes, source: str) -> list[dict]:
    root = ET.fromstring(raw)
    items = []
    for element in root.findall(".//item"):
        title = (element.findtext("title") or "").strip()
        link = (element.findtext("link") or "").strip()
        published = parse_date(element.findtext("pubDate") or "")
        if title and link.startswith("https://") and published:
            items.append({"title": title, "url": link, "published": published, "source": source})
    return items


def collect(queries: list[str], fixture: Path | None = None) -> tuple[list[dict], list[str]]:
    results, errors = [], []
    if fixture:
        try:
            return parse_feed(fixture.read_bytes(), "offline fixture"), []
        except (OSError, ET.ParseError) as error:
            return [], [f"Fixture error: {error}"]
    for query in queries:
        url = feed_url(query)
        # Restrict network access to an expected HTTPS RSS host.
        if urlparse(url).hostname != "news.google.com":
            errors.append("Unexpected RSS host blocked")
            continue
        try:
            request = Request(url, headers={"User-Agent": "QUOARA-Maze/0.1 (read-only RSS research)"})
            with urlopen(request, timeout=12) as response:
                raw = response.read(MAX_FEED_BYTES + 1)
            if len(raw) > MAX_FEED_BYTES:
                raise ValueError("RSS response exceeds size limit")
            results.extend(parse_feed(raw, query))
        except (OSError, ValueError, ET.ParseError) as error:
            errors.append(f"Could not read RSS search {query!r}: {type(error).__name__}")
    return results, errors


def score(item: dict, now: datetime) -> int | None:
    title = item["title"].lower()
    if not any(term in title for term in VIDEO_SIGNALS):
        return None
    if not any(term in title for term in BUYER_SIGNALS):
        return None
    days = (now - item["published"]).total_seconds() / 86400
    if days > 30 or days < -1:
        return None
    points = 30
    points += 20 if any(term in title for term in ("hiring", "looking for", "seeking", "wanted", "need a")) else 10
    points += 15 if any(term in title for term in STRONG_FIT) else 0
    points += 10 if "remote" in title else 0
    points += 15 if days <= 2 else 10 if days <= 7 else 5
    return min(points, 100)


def ranked(items: list[dict], now: datetime) -> list[dict]:
    matches = {}
    for item in items:
        points = score(item, now)
        if points is None:
            continue
        # Deduplicate identical headlines that appear in multiple feed searches.
        key = re.sub(r"[^a-z0-9]+", " ", item["title"].lower()).strip()
        row = {**item, "score": points, "status": "UNVERIFIED — review original listing and buyer"}
        if key not in matches or row["score"] > matches[key]["score"]:
            matches[key] = row
    return sorted(matches.values(), key=lambda item: (-item["score"], -item["published"].timestamp()))


def write_reports(rows: list[dict], errors: list[str], out: Path, now: datetime) -> None:
    out.mkdir(parents=True, exist_ok=True)
    with (out / "candidates.csv").open("w", newline="", encoding="utf-8") as fp:
        writer = csv.writer(fp)
        writer.writerow(("score", "published_utc", "title", "source_query", "research_url", "status"))
        for item in rows:
            writer.writerow((item["score"], item["published"].isoformat(), item["title"], item["source"], item["url"], item["status"]))
    lines = ["# QUOARA Maze — opportunity research", "", f"Generated: {now.isoformat()}", "", "**These are unverified research leads, not verified buyers, jobs or revenue.**", "", f"Candidates found: **{len(rows)}**", ""]
    if errors:
        lines.extend(["## Feed failures", ""] + [f"- {error}" for error in errors] + [""])
    for i, item in enumerate(rows[:20], 1):
        safe_title = item["title"].replace("\n", " ")
        lines.extend([f"{i}. **{safe_title}** — score {item['score']}/100", f"   - Published: {item['published'].date()} · [Research source]({item['url']})", "   - Status: UNVERIFIED", ""])
    if not rows:
        lines.extend(["No qualifying items returned. This is not evidence that no buyers exist.", ""])
    lines.extend(["## Before any outreach", "", "1. Open the original listing and confirm it still exists, its date, location, and real buyer.", "2. Confirm the decision-maker or published application route and any payment terms.", "3. Check for prior contact and portfolio accessibility.", "4. Customize a short proposal; obtain approval before sending.", "", "**No messages were sent and no transactions were initiated by this tool.**", ""])
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
    (out / "run.json").write_text(json.dumps({"generated_at": now.isoformat(), "candidate_count": len(rows), "errors": errors}, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="sources.json")
    parser.add_argument("--out", default="reports")
    parser.add_argument("--fixture", type=Path, help="Offline RSS XML fixture; makes zero network requests")
    parser.add_argument("--now", help="ISO-8601 UTC for deterministic offline tests")
    args = parser.parse_args()
    now = datetime.fromisoformat(args.now.replace("Z", "+00:00")) if args.now else datetime.now(timezone.utc)
    if now.tzinfo is None:
        parser.error("--now must specify a timezone")
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    queries = config["rss_queries"]
    if not isinstance(queries, list) or not all(isinstance(q, str) and q.strip() for q in queries):
        parser.error("rss_queries must be a list of nonempty strings")
    candidates, errors = collect(queries, args.fixture)
    matches = ranked(candidates, now.astimezone(timezone.utc))
    write_reports(matches, errors, Path(args.out), now.astimezone(timezone.utc))
    print(f"QUOARA Maze: {len(matches)} unverified candidates; {len(errors)} feed failures. Report: {args.out}/report.md")


if __name__ == "__main__":
    main()
