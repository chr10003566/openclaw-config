#!/usr/bin/env python3
"""Atomically update latest/high-impact delivery state."""

import argparse
import json
import os
import re
import tempfile


SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SCRIPT_DIR, "..", "data")
PUSHED_FILE = os.path.join(DATA_DIR, "pushed.json")
TRACKS = ("latest", "high_impact")


def canonical_id(paper_id):
    value = paper_id.strip()
    if value.startswith("http"):
        value = value.rsplit("/", 1)[-1]
    if value.startswith("arxiv:"):
        value = value[len("arxiv:") :]
    value = re.sub(r"v\d+$", "", value, flags=re.IGNORECASE)
    return f"arxiv:{value}" if value else ""


def _normalize(values):
    normalized = []
    for item in values or []:
        paper_id = item.get("id", "") if isinstance(item, dict) else item
        paper_id = canonical_id(paper_id)
        if paper_id and paper_id not in normalized:
            normalized.append(paper_id)
    return normalized


def load_state(path=PUSHED_FILE):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as handle:
            raw = json.load(handle)
    else:
        raw = {"pushed": []}

    tracks = raw.get("tracks")
    if not isinstance(tracks, dict):
        tracks = {"latest": raw.get("pushed", []), "high_impact": []}
    state = {
        "schema_version": 2,
        "tracks": {track: _normalize(tracks.get(track, [])) for track in TRACKS},
    }
    state["pushed"] = _normalize(
        state["tracks"]["latest"] + state["tracks"]["high_impact"]
    )
    return state


def add_to_track(state, track, paper_ids):
    existing = state["tracks"][track]
    added = []
    for paper_id in _normalize(paper_ids):
        if paper_id not in existing:
            existing.append(paper_id)
            added.append(paper_id)
    state["pushed"] = _normalize(
        state["tracks"]["latest"] + state["tracks"]["high_impact"]
    )
    return added


def save_state(state, path=PUSHED_FILE):
    data_dir = os.path.dirname(path)
    os.makedirs(data_dir, exist_ok=True)
    fd, temporary_path = tempfile.mkstemp(prefix="pushed-", suffix=".json", dir=data_dir)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(state, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, path)
    finally:
        if os.path.exists(temporary_path):
            os.unlink(temporary_path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("paper_ids", nargs="*", help="IDs assigned to --track")
    parser.add_argument("--track", choices=TRACKS, default="latest")
    parser.add_argument("--latest", nargs="*", default=[])
    parser.add_argument("--high-impact", nargs="*", default=[])
    parser.add_argument("--migrate", action="store_true", help="rewrite legacy state as v2")
    args = parser.parse_args()

    requests = {
        "latest": list(args.latest),
        "high_impact": list(args.high_impact),
    }
    requests[args.track].extend(args.paper_ids)
    if not args.migrate and not any(requests.values()):
        parser.error("provide paper IDs or use --migrate")

    state = load_state()
    added = {track: add_to_track(state, track, values) for track, values in requests.items()}
    save_state(state)
    print(
        f"Added latest={len(added['latest'])}, high_impact={len(added['high_impact'])}; "
        f"track totals latest={len(state['tracks']['latest'])}, "
        f"high_impact={len(state['tracks']['high_impact'])}, "
        f"union={len(state['pushed'])}"
    )


if __name__ == "__main__":
    main()
