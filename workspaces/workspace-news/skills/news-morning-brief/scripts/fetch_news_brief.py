#!/usr/bin/env python3

"""Collect a diverse, recent RSS candidate set for the news brief agent."""

import argparse
import html
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime


SOURCES = {
    "politics": [
        ("BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml"),
        ("BBC Middle East", "https://feeds.bbci.co.uk/news/world/middle_east/rss.xml"),
        ("BBC Europe", "https://feeds.bbci.co.uk/news/world/europe/rss.xml"),
        ("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml"),
        ("The Guardian World", "https://www.theguardian.com/world/rss"),
        ("Politico Europe", "https://www.politico.eu/feed/"),
        ("UN News", "https://news.un.org/feed/subscribe/en/news/all/rss.xml"),
    ],
    "industry": [
        ("36Kr", "https://www.36kr.com/feed"),
        ("TechCrunch AI", "https://techcrunch.com/category/artificial-intelligence/feed/"),
        ("TechCrunch Transportation", "https://techcrunch.com/category/transportation/feed/"),
        ("The Verge", "https://www.theverge.com/rss/index.xml"),
        ("The Robot Report", "https://www.therobotreport.com/feed/"),
        ("Robotics & Automation News", "https://roboticsandautomationnews.com/feed/"),
        ("Electrek", "https://electrek.co/feed/"),
    ],
}

KEYWORDS = {
    "politics": [
        "china", "中国", "beijing", "iran", "伊朗", "israel", "以色列",
        "gaza", "加沙", "middle east", "中东", "ukraine", "乌克兰", "russia",
        "俄罗斯", "european union", "欧盟", "nato", "北约", "sanction", "制裁",
        "ceasefire", "停火", "election", "选举", "war", "战争", "diplomacy",
        "外交", "tariff", "关税", "security", "安全", "parliament", "峰会",
    ],
    "industry": [
        "galbot", "银河通用", "galaxea", "星海图", "unitree", "宇树", "tars",
        "它石智航", "robot", "机器人", "embodied", "具身", "humanoid", "人形",
        "autonomous driving", "自动驾驶", "adas", "robotaxi", "智驾", "nio", "蔚来",
        "li auto", "理想", "xpeng", "小鹏", "xiaomi", "小米", "waymo", "tesla",
        "momenta", "apollo", "weride", "pony.ai", "zoox", "wayve", "mobileye",
        "end-to-end", "端到端", "world model", "世界模型", "vla", "gr00t",
    ],
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("politics", "industry", "all"), default="all")
    parser.add_argument("--hours", type=int, default=48, help="Preferred freshness window")
    parser.add_argument("--limit", type=int, default=30, help="Maximum selected candidates")
    parser.add_argument("--timeout", type=int, default=15, help="Per-feed timeout in seconds")
    return parser.parse_args()


def fetch_url(url: str, timeout: int) -> bytes:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 OpenClaw News Brief RSS Reader",
            "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def clean_text(value: str | None) -> str:
    text = html.unescape(value or "")
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def first_text(node: ET.Element, names: tuple[str, ...]) -> str:
    for child in node.iter():
        local_name = child.tag.rsplit("}", 1)[-1].lower()
        if local_name in names and child.text:
            return clean_text(child.text)
    return ""


def parse_timestamp(value: str) -> datetime | None:
    if not value:
        return None
    try:
        parsed = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def score_item(mode: str, title: str, summary: str, published_at: datetime | None) -> int:
    merged = f"{title} {summary}".lower()
    score = sum(2 for keyword in KEYWORDS[mode] if keyword.lower() in merged)
    if published_at:
        age = datetime.now(timezone.utc) - published_at
        if age <= timedelta(hours=24):
            score += 5
        elif age <= timedelta(hours=48):
            score += 3
        elif age <= timedelta(hours=72):
            score += 1
    return score


def parse_feed(mode: str, source: str, raw: bytes) -> list[dict]:
    root = ET.fromstring(raw)
    entries = [node for node in root.iter() if node.tag.rsplit("}", 1)[-1].lower() in {"item", "entry"}]
    items = []
    for entry in entries:
        title = first_text(entry, ("title",))
        if not title:
            continue
        summary = first_text(entry, ("description", "summary", "content"))
        published = first_text(entry, ("pubdate", "published", "updated", "date"))
        link = first_text(entry, ("link", "guid"))
        if not link:
            for child in entry.iter():
                if child.tag.rsplit("}", 1)[-1].lower() == "link" and child.attrib.get("href"):
                    link = child.attrib["href"]
                    break
        published_at = parse_timestamp(published)
        items.append(
            {
                "mode": mode,
                "source": source,
                "title": title,
                "link": link,
                "summary": summary[:500],
                "published": published,
                "published_at": published_at.isoformat() if published_at else None,
                "score": score_item(mode, title, summary, published_at),
            }
        )
    return items


def normalized_title(title: str) -> str:
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", title.lower())


def select_diverse(items: list[dict], limit: int, hours: int) -> list[dict]:
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    recent = [
        item for item in items
        if item["published_at"] is None or datetime.fromisoformat(item["published_at"]) >= cutoff
    ]
    pool = recent if len(recent) >= min(8, limit) else items
    pool.sort(key=lambda item: (item["score"], item["published_at"] or ""), reverse=True)

    selected: list[dict] = []
    seen_titles: set[str] = set()
    per_source: dict[str, int] = {}
    source_cap = max(3, limit // 4)
    for item in pool:
        key = normalized_title(item["title"])
        if not key or key in seen_titles or per_source.get(item["source"], 0) >= source_cap:
            continue
        selected.append(item)
        seen_titles.add(key)
        per_source[item["source"]] = per_source.get(item["source"], 0) + 1
        if len(selected) >= limit:
            break
    return selected


def main() -> None:
    args = parse_args()
    modes = tuple(SOURCES) if args.mode == "all" else (args.mode,)
    all_items: list[dict] = []
    errors: list[dict] = []

    for mode in modes:
        for source, url in SOURCES[mode]:
            try:
                all_items.extend(parse_feed(mode, source, fetch_url(url, args.timeout)))
            except Exception as exc:  # Keep partial results when a feed is unavailable.
                errors.append({"mode": mode, "source": source, "url": url, "error": f"{type(exc).__name__}: {exc}"})

    selected = select_diverse(all_items, max(1, args.limit), max(1, args.hours))
    output = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mode": args.mode,
        "freshness_hours": args.hours,
        "source_count": sum(len(SOURCES[mode]) for mode in modes),
        "item_count": len(all_items),
        "selected_count": len(selected),
        "items": selected,
        "errors": errors,
        "note": "RSS is discovery input; scheduled briefs must add targeted web search and verification.",
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
