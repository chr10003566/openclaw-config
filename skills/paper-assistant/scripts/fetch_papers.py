#!/usr/bin/env python3
"""Fetch and rank recent autonomous-driving and embodied-AI papers."""

import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET


SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SCRIPT_DIR, "..", "data")
PUSHED_FILE = os.path.join(DATA_DIR, "pushed.json")
ARXIV_API = "https://export.arxiv.org/api/query"

# Broad retrieval terms are intentionally followed by strict local classification.
ARXIV_TERMS = [
    '"autonomous driving"',
    '"self-driving"',
    '"end-to-end driving"',
    '"3d object detection"',
    '"occupancy prediction"',
    '"motion forecasting"',
    '"embodied ai"',
    '"robot manipulation"',
    '"vision-language-action"',
    '"robot navigation"',
    '"humanoid robot"',
    '"robot learning"',
]

# A paper must hit at least one domain anchor. Generic method words such as RL,
# diffusion, VLM and world model are boosts only; they are not domain evidence.
DOMAIN_ANCHORS = {
    "autonomous_driving": {
        "autonomous driving": 45,
        "self-driving": 45,
        "automated driving": 40,
        "autonomous vehicle": 35,
        "end-to-end driving": 40,
        "driving policy": 35,
        "driving scene": 25,
        "driving trajectory": 25,
        "bev perception": 30,
        "3d object detection": 25,
        "occupancy prediction": 30,
        "occupancy network": 25,
    },
    "embodied_ai": {
        "embodied ai": 45,
        "embodied intelligence": 45,
        "vision-language-action": 45,
        "vision language action": 45,
        "robot manipulation": 40,
        "robotic manipulation": 40,
        "robot learning": 35,
        "robot navigation": 35,
        "robotic navigation": 35,
        "humanoid robot": 35,
        "mobile manipulation": 35,
        "dexterous manipulation": 35,
        "robot policy": 30,
        "robot control": 30,
        "robotic control": 30,
    },
}

EMBODIED_CONDITIONAL_ANCHORS = {
    "robot navigation",
    "robotic navigation",
    "humanoid robot",
    "robot control",
    "robotic control",
}

AI_CUES = [
    "learning",
    "policy",
    "neural network",
    "transformer",
    "vision-language",
    "vision language",
    "foundation model",
    "world model",
    "representation",
    "reinforcement",
    "imitation",
    "dataset",
    "benchmark",
]

DRIVING_SCENE_CUES = [
    "vehicle",
    "traffic",
    "road",
    "driving system",
    "driving benchmark",
    "nuscenes",
    "waymo",
    "carla",
    "bench2drive",
    "v2x",
    "lidar",
    "bird's-eye-view",
]

HUMAN_DRIVING_HINTS = [
    "driving simulator study",
    "driver behavior",
    "driver behaviour",
    "human driver",
    "participants",
    "eye movement",
]

METHOD_TAGS = {
    "vla": 12,
    "vision-language-action": 12,
    "vlm": 6,
    "vision-language model": 6,
    "world model": 10,
    "diffusion": 6,
    "reinforcement learning": 8,
    "occupancy": 8,
    "3dgs": 8,
    "gaussian splatting": 8,
    "motion prediction": 8,
    "motion forecasting": 8,
    "end-to-end": 6,
    "sim2real": 8,
    "real2sim": 8,
    "grasp": 6,
    "locomotion": 6,
}

TARGET_INSTITUTIONS = [
    "tesla",
    "waymo",
    "wayve",
    "li auto",
    "horizon robotics",
    "xpeng",
    "huawei noah",
    "opendrivelab",
]

EXCLUSION_HINTS = [
    "video game",
    "text-only",
    "language model reasoning",
    "software agent",
]


def canonical_id(paper_id):
    """Normalize arXiv IDs so a later version is not pushed as a new paper."""
    value = paper_id.strip()
    if value.startswith("http"):
        value = value.rsplit("/", 1)[-1]
    if value.startswith("arxiv:"):
        value = value[len("arxiv:") :]
    value = re.sub(r"v\d+$", "", value, flags=re.IGNORECASE)
    return f"arxiv:{value}" if value else ""


def load_pushed(path=PUSHED_FILE):
    if not os.path.exists(path):
        return set()
    with open(path, "r", encoding="utf-8") as handle:
        data = json.load(handle)
    values = data.get("pushed", [])
    # Accept both the legacy string list and future metadata objects.
    ids = (item.get("id", "") if isinstance(item, dict) else item for item in values)
    return {canonical_id(item) for item in ids if item}


def _contains(text, term):
    if re.fullmatch(r"[a-z0-9-]+", term):
        return re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", text) is not None
    return term in text


def classify_paper(text_block, title=""):
    """Return domain labels, score and method tags for a title/abstract block."""
    text = " ".join(text_block.lower().split())
    title_text = " ".join(title.lower().split())
    domain_scores = {}
    for domain, anchors in DOMAIN_ANCHORS.items():
        matched = [term for term in anchors if _contains(text, term)]
        if domain == "embodied_ai" and matched:
            unconditional = [term for term in matched if term not in EMBODIED_CONDITIONAL_ANCHORS]
            if not unconditional and not any(_contains(text, cue) for cue in AI_CUES):
                matched = []
        if domain == "autonomous_driving" and title_text:
            human_study = any(_contains(text, hint) for hint in HUMAN_DRIVING_HINTS)
            title_has_anchor = any(_contains(title_text, term) for term in anchors)
            autonomous_title = any(
                _contains(title_text, hint)
                for hint in ("autonomous driving", "automated driving", "self-driving")
            )
            if human_study and not autonomous_title:
                matched = []
            elif not title_has_anchor and len(matched) == 1:
                # A generic method paper that merely lists autonomous driving as
                # a possible application is not an autonomous-driving paper.
                if not any(_contains(text, cue) for cue in DRIVING_SCENE_CUES):
                    matched = []
        score = sum(anchors[term] for term in matched)
        score += sum(anchors[term] for term in matched if _contains(title_text, term))
        if score:
            domain_scores[domain] = score

    if not domain_scores:
        return [], 0, []

    tags = [term for term in METHOD_TAGS if _contains(text, term)]
    method_score = sum(METHOD_TAGS[tag] for tag in tags)
    institution_score = 30 * sum(_contains(text, name) for name in TARGET_INSTITUTIONS)
    exclusion_penalty = 20 * sum(_contains(text, hint) for hint in EXCLUSION_HINTS)
    score = max(domain_scores.values()) + method_score + institution_score - exclusion_penalty
    domains = sorted(domain_scores, key=domain_scores.get, reverse=True)
    return domains, score, tags


def fetch_arxiv(max_results=300):
    query = " OR ".join(f"all:{term}" for term in ARXIV_TERMS)
    params = urllib.parse.urlencode(
        {
            "search_query": query,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
            "max_results": max_results,
        }
    )
    request = urllib.request.Request(f"{ARXIV_API}?{params}")
    request.add_header("User-Agent", "paper-assistant/3.0")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = response.read().decode()
    except Exception as exc:
        print(f"[ERROR] Failed to fetch arXiv: {exc}", file=sys.stderr)
        return None

    namespace = {
        "a": "http://www.w3.org/2005/Atom",
        "arxiv": "http://arxiv.org/schemas/atom",
    }
    root = ET.fromstring(payload)
    papers = []
    for entry in root.findall("a:entry", namespace):
        published_node = entry.find("a:published", namespace)
        title_node = entry.find("a:title", namespace)
        summary_node = entry.find("a:summary", namespace)
        id_node = entry.find("a:id", namespace)
        if None in (published_node, title_node, summary_node, id_node):
            continue

        published = published_node.text[:10]
        if published < "2025-01-01":
            continue

        title = " ".join(title_node.text.split())
        abstract = " ".join(summary_node.text.split())
        comment_node = entry.find("arxiv:comment", namespace)
        comment = comment_node.text if comment_node is not None and comment_node.text else ""
        domains, score, tags = classify_paper(f"{title} {abstract} {comment}", title=title)
        if not domains:
            continue

        raw_id = id_node.text.rsplit("/", 1)[-1]
        authors = []
        for author in entry.findall("a:author", namespace):
            name = author.find("a:name", namespace)
            if name is not None and name.text:
                authors.append(name.text)

        papers.append(
            {
                "id": f"arxiv:{raw_id}",
                "canonical_id": canonical_id(raw_id),
                "title": title,
                "authors": authors,
                "abstract": abstract,
                "url": f"https://arxiv.org/abs/{raw_id}",
                "pdf": f"https://arxiv.org/pdf/{raw_id}",
                "published": published,
                "venue": "arXiv preprint",
                "domains": domains,
                "score": score,
                "tags": tags,
            }
        )
    return papers


def select_balanced(papers, limit=10):
    """Prefer a 50/50 domain split, then backfill from either domain."""
    if limit <= 0:
        return []

    unique = {}
    for paper in papers:
        key = paper.get("canonical_id") or canonical_id(paper["id"])
        current = unique.get(key)
        if current is None or paper["score"] > current["score"]:
            unique[key] = paper

    ranked = sorted(
        unique.values(),
        # A daily feed should exhaust the newest release date before older backlog;
        # relevance score breaks ties among papers from the same date.
        key=lambda paper: (paper.get("published", ""), paper.get("score", 0)),
        reverse=True,
    )
    driving_target = limit // 2
    embodied_target = limit - driving_target
    selected = []
    selected_ids = set()

    def take(domain, count):
        for paper in ranked:
            key = paper.get("canonical_id") or canonical_id(paper["id"])
            if len([p for p in selected if p.get("selected_domain") == domain]) >= count:
                break
            if key in selected_ids or domain not in paper.get("domains", []):
                continue
            item = dict(paper)
            item["selected_domain"] = domain
            selected.append(item)
            selected_ids.add(key)

    take("autonomous_driving", driving_target)
    take("embodied_ai", embodied_target)

    for paper in ranked:
        if len(selected) >= limit:
            break
        key = paper.get("canonical_id") or canonical_id(paper["id"])
        if key in selected_ids:
            continue
        item = dict(paper)
        item["selected_domain"] = paper.get("domains", ["unknown"])[0]
        selected.append(item)
        selected_ids.add(key)

    return sorted(
        selected,
        key=lambda paper: (paper.get("published", ""), paper.get("score", 0)),
        reverse=True,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=10, help="papers to output")
    parser.add_argument("--max-results", type=int, default=300, help="arXiv rows to scan")
    args = parser.parse_args()

    pushed = load_pushed()
    papers = fetch_arxiv(max_results=args.max_results)
    if papers is None:
        sys.exit(3)
    candidates = [paper for paper in papers if paper["canonical_id"] not in pushed]
    selected = select_balanced(candidates, limit=args.limit)
    counts = {
        domain: sum(paper["selected_domain"] == domain for paper in selected)
        for domain in ("autonomous_driving", "embodied_ai")
    }
    print(
        f"[INFO] relevant={len(papers)} unpushed={len(candidates)} selected={len(selected)} "
        f"driving={counts['autonomous_driving']} embodied={counts['embodied_ai']}",
        file=sys.stderr,
    )
    json.dump(selected, sys.stdout, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
