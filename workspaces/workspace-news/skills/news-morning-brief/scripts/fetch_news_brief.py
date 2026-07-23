#!/usr/bin/env python3

import html
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

SOURCES = [
    {
        "name": "36Kr",
        "url": "https://www.36kr.com/feed",
    },
    {
        "name": "TechCrunch AI",
        "url": "https://techcrunch.com/category/artificial-intelligence/feed/",
    },
]

KEYWORDS = [
    "AI",
    "人工智能",
    "大模型",
    "模型",
    "Agent",
    "智能体",
    "自动化",
    "企业服务",
    "创业",
    "融资",
    "产品",
    "商业化",
    "应用",
    "LLM",
    "OpenAI",
    "startup",
    "product",
    "funding",
    "automation",
    "enterprise",
    "agent",
]


def fetch_url(url: str, timeout: int = 20) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 OpenClaw Morning Brief RSS Reader",
            "Accept": "application/rss+xml, application/xml, text/xml, */*",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def clean_text(text: str) -> str:
    text = html.unescape(text or "")
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def score_item(title: str, summary: str) -> int:
    merged = f"{title} {summary}".lower()
    score = 0
    for kw in KEYWORDS:
        if kw.lower() in merged:
            score += 1
    return score


def parse_feed(source_name: str, raw: bytes) -> list[dict]:
    root = ET.fromstring(raw)
    items = []

    # RSS
    for item in root.findall(".//item"):
        title = clean_text(item.findtext("title"))
        link = clean_text(item.findtext("link"))
        summary = clean_text(item.findtext("description"))
        published = clean_text(item.findtext("pubDate"))

        if not title:
            continue

        items.append(
            {
                "source": source_name,
                "title": title,
                "link": link,
                "summary": summary[:400],
                "published": published,
                "score": score_item(title, summary),
            }
        )

    # Atom fallback
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    for entry in root.findall(".//atom:entry", ns):
        title = clean_text(entry.findtext("atom:title", default="", namespaces=ns))
        summary = clean_text(entry.findtext("atom:summary", default="", namespaces=ns))
        published = clean_text(entry.findtext("atom:updated", default="", namespaces=ns))

        link = ""
        for link_node in entry.findall("atom:link", ns):
            link = link_node.attrib.get("href", "")
            if link:
                break

        if not title:
            continue

        items.append(
            {
                "source": source_name,
                "title": title,
                "link": link,
                "summary": summary[:400],
                "published": published,
                "score": score_item(title, summary),
            }
        )

    return items


def main() -> None:
    all_items = []
    errors = []

    for source in SOURCES:
        try:
            raw = fetch_url(source["url"])
            parsed = parse_feed(source["name"], raw)
            all_items.extend(parsed)
        except Exception as exc:
            errors.append(
                {
                    "source": source["name"],
                    "url": source["url"],
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )

    ranked = sorted(all_items, key=lambda x: x.get("score", 0), reverse=True)

    selected = [item for item in ranked if item.get("score", 0) > 0][:10]

    if len(selected) < 8:
        seen = {item["title"] for item in selected}
        for item in all_items:
            if item["title"] not in seen:
                selected.append(item)
                seen.add(item["title"])
            if len(selected) >= 10:
                break

    output = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_count": len(SOURCES),
        "item_count": len(all_items),
        "selected_count": len(selected),
        "items": selected,
        "errors": errors,
    }

    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
