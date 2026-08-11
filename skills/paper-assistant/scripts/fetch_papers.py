#!/usr/bin/env python3
"""Fetch and rank recent autonomous-driving and embodied-AI papers."""

import argparse
from datetime import date, datetime, timedelta
import json
import math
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
OPENALEX_API = "https://api.openalex.org/works"
HIGH_IMPACT_MIN_AGE_DAYS = 30
HIGH_IMPACT_MAX_AGE_DAYS = 548
OPENALEX_IMPACT_QUERIES = [
    '"autonomous driving"',
    '"end-to-end autonomous driving"',
    '"trajectory prediction" "autonomous driving"',
    '"foundation model" "autonomous driving"',
    '"embodied AI"',
    '"vision-language-action"',
    '"robot manipulation"',
    '"robot learning"',
]
OPENALEX_MIN_CITATIONS = 5
OPENALEX_ARXIV_SOURCE_ID = "S4306400194"

TRACK_LATEST = "latest"
TRACK_HIGH_IMPACT = "high_impact"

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

# High-impact discovery is deliberately stricter than recent-paper retrieval.
# OpenAlex full-text search can return a generic method paper that mentions a
# target domain only as one possible application, so require domain evidence in
# the title before calling it a retrospective recommendation for that domain.
IMPACT_TITLE_ANCHORS = {
    "autonomous_driving": (
        "autonomous driving",
        "automated driving",
        "self-driving",
        "autonomous vehicle",
        "end-to-end driving",
        "driving policy",
        "driving scene",
        "driving trajectory",
        "driving foundation model",
        "driving world model",
    ),
    "embodied_ai": (
        "embodied ai",
        "embodied intelligence",
        "vision-language-action",
        "vision language action",
        "robot manipulation",
        "robotic manipulation",
        "robot learning",
        "robot policy",
        "robot navigation",
        "robotic navigation",
        "humanoid robot",
        "mobile manipulation",
        "dexterous manipulation",
    ),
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


def load_push_state(path=PUSHED_FILE):
    if not os.path.exists(path):
        return {TRACK_LATEST: set(), TRACK_HIGH_IMPACT: set()}
    with open(path, "r", encoding="utf-8") as handle:
        data = json.load(handle)

    tracks = data.get("tracks")
    if not isinstance(tracks, dict):
        # Legacy history represents previous daily/latest deliveries. It must
        # not block a later high-impact retrospective recommendation.
        tracks = {TRACK_LATEST: data.get("pushed", []), TRACK_HIGH_IMPACT: []}

    result = {}
    for track in (TRACK_LATEST, TRACK_HIGH_IMPACT):
        values = tracks.get(track, [])
        ids = (item.get("id", "") if isinstance(item, dict) else item for item in values)
        result[track] = {canonical_id(item) for item in ids if item}
    return result


def load_pushed(path=PUSHED_FILE, track=TRACK_LATEST):
    """Backward-compatible track-specific pushed-ID loader."""
    return load_push_state(path).get(track, set())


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


def classify_impact_title(title, domains):
    """Keep only domains explicitly represented in a high-impact paper title."""
    title_text = " ".join(title.lower().split())
    return [
        domain
        for domain in domains
        if any(_contains(title_text, anchor) for anchor in IMPACT_TITLE_ANCHORS[domain])
    ]


def fetch_arxiv(max_results=300, sort_by="submittedDate"):
    query = " OR ".join(f"all:{term}" for term in ARXIV_TERMS)
    params = urllib.parse.urlencode(
        {
            "search_query": query,
            "sortBy": sort_by,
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
                "comment": comment,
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


def _arxiv_id_from_url(value):
    if not value:
        return ""
    match = re.search(r"arxiv\.org/(?:abs|pdf)/([0-9]{4}\.[0-9]{4,5})", value, re.I)
    if not match:
        match = re.search(r"arxiv[\.:/]([0-9]{4}\.[0-9]{4,5})", value, re.I)
    return canonical_id(match.group(1)) if match else ""


def _arxiv_id_from_location(location):
    return _arxiv_id_from_url(location.get("landing_page_url")) or _arxiv_id_from_url(
        location.get("id")
    )


def _abstract_from_inverted_index(inverted):
    if not inverted:
        return ""
    positions = []
    for word, indexes in inverted.items():
        positions.extend((index, word) for index in indexes)
    return " ".join(word for _, word in sorted(positions))


def _institutions_from_authorships(authorships):
    institutions = []
    for authorship in authorships or []:
        for institution in authorship.get("institutions") or []:
            name = " ".join((institution.get("display_name") or "").split())
            if name and name not in institutions:
                institutions.append(name)
    return institutions


def fetch_openalex_institutions(papers, batch_size=25):
    """Resolve author institutions for arXiv papers through OpenAlex."""
    paper_ids = []
    for paper in papers:
        paper_id = paper.get("canonical_id") or canonical_id(paper["id"])
        if paper_id and paper_id not in paper_ids:
            paper_ids.append(paper_id)

    institutions = {}
    batch_size = min(50, max(1, batch_size))
    for offset in range(0, len(paper_ids), batch_size):
        batch = paper_ids[offset : offset + batch_size]
        landing_pages = "|".join(
            f"http://arxiv.org/abs/{paper_id.split(':', 1)[-1]}" for paper_id in batch
        )
        params = urllib.parse.urlencode(
            {
                "filter": f"locations.landing_page_url:{landing_pages}",
                "per_page": batch_size,
                "select": "locations,authorships",
            }
        )
        request = urllib.request.Request(f"{OPENALEX_API}?{params}")
        request.add_header("User-Agent", "paper-assistant/4.0")
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = json.loads(response.read().decode())
        except Exception as exc:
            print(f"[WARN] OpenAlex institution lookup failed: {exc}", file=sys.stderr)
            continue

        for work in payload.get("results", []):
            paper_id = ""
            for location in work.get("locations") or []:
                paper_id = _arxiv_id_from_location(location)
                if paper_id:
                    break
            if paper_id:
                institutions[paper_id] = _institutions_from_authorships(
                    work.get("authorships")
                )
    return institutions


def enrich_institutions(papers):
    """Attach verified institutions without inferring missing affiliations."""
    unresolved = [paper for paper in papers if not paper.get("institutions")]
    resolved = fetch_openalex_institutions(unresolved) if unresolved else {}
    enriched = []
    for paper in papers:
        item = dict(paper)
        paper_id = item.get("canonical_id") or canonical_id(item["id"])
        item["institutions"] = list(item.get("institutions") or resolved.get(paper_id, []))
        item["institution_source"] = "OpenAlex" if item["institutions"] else None
        enriched.append(item)
    return enriched


def fetch_openalex_impact_candidates(today=None, per_query=100):
    """Discover highly cited domain papers directly from OpenAlex."""
    today = today or date.today()
    per_query = min(100, max(1, per_query))
    from_date = today - timedelta(days=HIGH_IMPACT_MAX_AGE_DAYS)
    to_date = today - timedelta(days=HIGH_IMPACT_MIN_AGE_DAYS)
    fields = ",".join(
        [
            "id",
            "display_name",
            "abstract_inverted_index",
            "authorships",
            "cited_by_count",
            "publication_date",
            "fwci",
            "citation_normalized_percentile",
            "cited_by_percentile_year",
            "locations",
            "primary_location",
            "is_retracted",
        ]
    )
    discovered = []
    metrics = {}

    for query in OPENALEX_IMPACT_QUERIES:
        params = urllib.parse.urlencode(
            {
                "search": query,
                "filter": (
                    f"from_publication_date:{from_date.isoformat()},"
                    f"to_publication_date:{to_date.isoformat()},"
                    f"cited_by_count:>{OPENALEX_MIN_CITATIONS},"
                    f"locations.source.id:{OPENALEX_ARXIV_SOURCE_ID}"
                ),
                "sort": "cited_by_count:desc",
                "per_page": per_query,
                "select": fields,
            }
        )
        request = urllib.request.Request(f"{OPENALEX_API}?{params}")
        request.add_header("User-Agent", "paper-assistant/4.0")
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = json.loads(response.read().decode())
        except Exception as exc:
            print(f"[WARN] OpenAlex impact search failed for {query}: {exc}", file=sys.stderr)
            continue

        for work in payload.get("results", []):
            if work.get("is_retracted"):
                continue
            matched_id = ""
            matched_location = None
            for location in work.get("locations") or []:
                matched_id = _arxiv_id_from_location(location)
                if matched_id:
                    matched_location = location
                    break
            if not matched_id or not matched_location:
                continue

            title = " ".join((work.get("display_name") or "").split())
            abstract = _abstract_from_inverted_index(work.get("abstract_inverted_index"))
            domains, score, tags = classify_paper(f"{title} {abstract}", title=title)
            domains = classify_impact_title(title, domains)
            if not domains:
                continue
            authors = []
            for authorship in work.get("authorships") or []:
                name = (authorship.get("author") or {}).get("display_name")
                if name:
                    authors.append(name)
            short_id = matched_id.split(":", 1)[-1]
            primary_source = ((work.get("primary_location") or {}).get("source") or {})
            authorships = work.get("authorships") or []
            discovered.append(
                {
                    "id": matched_id,
                    "canonical_id": matched_id,
                    "title": title,
                    "authors": authors,
                    "institutions": _institutions_from_authorships(authorships),
                    "abstract": abstract,
                    "comment": "",
                    "url": f"https://arxiv.org/abs/{short_id}",
                    "pdf": matched_location.get("pdf_url")
                    or f"https://arxiv.org/pdf/{short_id}",
                    "published": work.get("publication_date"),
                    "venue": primary_source.get("display_name") or "arXiv preprint",
                    "domains": domains,
                    "score": score,
                    "tags": tags,
                }
            )
            percentile = work.get("citation_normalized_percentile") or {}
            year_percentile = work.get("cited_by_percentile_year") or {}
            metrics[matched_id] = {
                "source": "OpenAlex",
                "openalex_id": work.get("id"),
                "citation_count": int(work.get("cited_by_count") or 0),
                "fwci": work.get("fwci"),
                "citation_percentile": percentile.get("value"),
                "top_1_percent": bool(percentile.get("is_in_top_1_percent")),
                "top_10_percent": bool(percentile.get("is_in_top_10_percent")),
                "year_percentile_min": year_percentile.get("min"),
                "year_percentile_max": year_percentile.get("max"),
                "measured_at": today.isoformat(),
            }
    return _deduplicate_papers(discovered), metrics


def enrich_impact_metrics(papers, metrics, today=None):
    """Attach age-normalized impact scores and human-readable evidence."""
    today = today or date.today()
    enriched = []
    for paper in papers:
        paper_id = paper.get("canonical_id") or canonical_id(paper["id"])
        metric = metrics.get(paper_id)
        if not metric:
            continue
        try:
            published = datetime.strptime(paper["published"], "%Y-%m-%d").date()
        except (KeyError, TypeError, ValueError):
            continue
        age_days = max(1, (today - published).days)
        if not HIGH_IMPACT_MIN_AGE_DAYS <= age_days <= HIGH_IMPACT_MAX_AGE_DAYS:
            continue

        citations = metric["citation_count"]
        age_months = max(1.0, age_days / 30.4375)
        velocity = citations / age_months
        fwci = float(metric.get("fwci") or 0.0)
        percentile = float(metric.get("citation_percentile") or 0.0)
        if citations < 2 and velocity < 0.5 and fwci < 2.0:
            continue

        impact_score = (
            30.0 * math.log1p(citations)
            + 50.0 * math.log1p(velocity)
            + 15.0 * math.log1p(max(0.0, fwci))
            + 25.0 * percentile
            + 0.15 * paper.get("score", 0)
        )
        evidence = [f"OpenAlex 引用 {citations} 次", f"月均 {velocity:.1f} 次"]
        if fwci:
            evidence.append(f"FWCI {fwci:.1f}")
        if metric.get("top_1_percent"):
            evidence.append("同类前 1%")
        elif metric.get("top_10_percent"):
            evidence.append("同类前 10%")

        item = dict(paper)
        item["impact_score"] = round(impact_score, 2)
        item["quality_metrics"] = {
            **metric,
            "paper_age_days": age_days,
            "citation_velocity_per_month": round(velocity, 2),
        }
        item["recommendation_type"] = "高影响回顾"
        item["feed_track"] = TRACK_HIGH_IMPACT
        item["selection_reason"] = "；".join(evidence)
        enriched.append(item)
    return enriched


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


def _deduplicate_papers(papers):
    unique = {}
    for paper in papers:
        key = paper.get("canonical_id") or canonical_id(paper["id"])
        current = unique.get(key)
        if current is None or paper.get("score", 0) > current.get("score", 0):
            unique[key] = paper
    return list(unique.values())


def select_dual_feed(recent_papers, impact_papers, pushed_state, limit=10):
    """Select 60% latest and 40% high-impact while keeping domains balanced."""
    domains = ("autonomous_driving", "embodied_ai")
    domain_targets = {
        "autonomous_driving": limit // 2,
        "embodied_ai": limit - (limit // 2),
    }
    latest_targets = {
        domain: int(math.ceil(domain_targets[domain] * 0.6)) for domain in domains
    }
    impact_targets = {
        domain: domain_targets[domain] - latest_targets[domain] for domain in domains
    }

    latest_ranked = sorted(
        _deduplicate_papers(recent_papers),
        key=lambda paper: (paper.get("published", ""), paper.get("score", 0)),
        reverse=True,
    )
    impact_ranked = sorted(
        _deduplicate_papers(impact_papers),
        key=lambda paper: (
            paper.get("impact_score", 0),
            (paper.get("quality_metrics") or {}).get("citation_count", 0),
            paper.get("score", 0),
        ),
        reverse=True,
    )
    pushed_latest = pushed_state.get(TRACK_LATEST, set())
    pushed_impact = pushed_state.get(TRACK_HIGH_IMPACT, set())
    selected = []
    selected_ids = set()

    def domain_count(domain):
        return sum(item.get("selected_domain") == domain for item in selected)

    def track_domain_count(track, domain):
        return sum(
            item.get("feed_track") == track and item.get("selected_domain") == domain
            for item in selected
        )

    def take(ranked, domain, track, count):
        pushed = pushed_latest if track == TRACK_LATEST else pushed_impact
        for paper in ranked:
            if track_domain_count(track, domain) >= count:
                break
            key = paper.get("canonical_id") or canonical_id(paper["id"])
            if key in selected_ids or key in pushed or domain not in paper.get("domains", []):
                continue
            item = dict(paper)
            item["selected_domain"] = domain
            item["feed_track"] = track
            if track == TRACK_LATEST:
                item["recommendation_type"] = "最新前沿"
                item["selection_reason"] = f"arXiv {paper.get('published', '')} 新发布"
            selected.append(item)
            selected_ids.add(key)

    for domain in domains:
        take(latest_ranked, domain, TRACK_LATEST, latest_targets[domain])
    for domain in domains:
        take(impact_ranked, domain, TRACK_HIGH_IMPACT, impact_targets[domain])

    # If a track lacks candidates, preserve the 5/5 domain contract by filling
    # from the other track before allowing a cross-domain fallback.
    for domain in domains:
        while domain_count(domain) < domain_targets[domain]:
            before = len(selected)
            take(
                latest_ranked,
                domain,
                TRACK_LATEST,
                track_domain_count(TRACK_LATEST, domain) + 1,
            )
            if domain_count(domain) >= domain_targets[domain]:
                break
            take(
                impact_ranked,
                domain,
                TRACK_HIGH_IMPACT,
                track_domain_count(TRACK_HIGH_IMPACT, domain) + 1,
            )
            if len(selected) == before:
                break

    # Final fallback only applies when one domain truly has too few candidates.
    for ranked, track, pushed in (
        (latest_ranked, TRACK_LATEST, pushed_latest),
        (impact_ranked, TRACK_HIGH_IMPACT, pushed_impact),
    ):
        for paper in ranked:
            if len(selected) >= limit:
                break
            key = paper.get("canonical_id") or canonical_id(paper["id"])
            if key in selected_ids or key in pushed:
                continue
            item = dict(paper)
            item["selected_domain"] = paper.get("domains", ["unknown"])[0]
            item["feed_track"] = track
            if track == TRACK_LATEST:
                item["recommendation_type"] = "最新前沿"
                item["selection_reason"] = f"arXiv {paper.get('published', '')} 新发布"
            selected.append(item)
            selected_ids.add(key)

    return selected[:limit]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=10, help="papers to output")
    parser.add_argument("--max-results", type=int, default=300, help="recent arXiv rows to scan")
    parser.add_argument(
        "--impact-per-query", type=int, default=100, help="OpenAlex rows per impact query"
    )
    args = parser.parse_args()

    pushed_state = load_push_state()
    recent_papers = fetch_arxiv(max_results=args.max_results, sort_by="submittedDate")
    if recent_papers is None:
        sys.exit(3)

    impact_pool, openalex_metrics = fetch_openalex_impact_candidates(
        per_query=args.impact_per_query
    )
    impact_unpushed = [
        paper
        for paper in impact_pool
        if paper["canonical_id"] not in pushed_state[TRACK_HIGH_IMPACT]
    ]
    impact_papers = enrich_impact_metrics(impact_unpushed, openalex_metrics)
    selected = select_dual_feed(recent_papers, impact_papers, pushed_state, limit=args.limit)
    selected = enrich_institutions(selected)
    counts = {
        domain: sum(paper["selected_domain"] == domain for paper in selected)
        for domain in ("autonomous_driving", "embodied_ai")
    }
    track_counts = {
        track: sum(paper.get("feed_track") == track for paper in selected)
        for track in (TRACK_LATEST, TRACK_HIGH_IMPACT)
    }
    institution_count = sum(bool(paper.get("institutions")) for paper in selected)
    print(
        f"[INFO] recent={len(recent_papers)} impact_eligible={len(impact_papers)} "
        f"selected={len(selected)} latest={track_counts[TRACK_LATEST]} "
        f"high_impact={track_counts[TRACK_HIGH_IMPACT]} "
        f"driving={counts['autonomous_driving']} embodied={counts['embodied_ai']} "
        f"institutions={institution_count}/{len(selected)}",
        file=sys.stderr,
    )
    json.dump(selected, sys.stdout, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
