#!/usr/bin/env python3
"""Atomically add one or more paper IDs to data/pushed.json."""

import json
import os
import re
import sys
import tempfile


SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SCRIPT_DIR, "..", "data")
PUSHED_FILE = os.path.join(DATA_DIR, "pushed.json")


def canonical_id(paper_id):
    value = paper_id.strip()
    if value.startswith("http"):
        value = value.rsplit("/", 1)[-1]
    if value.startswith("arxiv:"):
        value = value[len("arxiv:") :]
    value = re.sub(r"v\d+$", "", value, flags=re.IGNORECASE)
    return f"arxiv:{value}" if value else ""


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 mark_push.py <paper_id> [paper_id ...]", file=sys.stderr)
        sys.exit(1)

    requested = [canonical_id(value) for value in sys.argv[1:]]
    if any(not value for value in requested):
        print("Paper IDs must not be empty", file=sys.stderr)
        sys.exit(2)

    os.makedirs(DATA_DIR, exist_ok=True)
    if os.path.exists(PUSHED_FILE):
        with open(PUSHED_FILE, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    else:
        data = {"pushed": []}

    existing = []
    for item in data.get("pushed", []):
        paper_id = item.get("id", "") if isinstance(item, dict) else item
        normalized = canonical_id(paper_id)
        if normalized and normalized not in existing:
            existing.append(normalized)

    added = []
    for paper_id in requested:
        if paper_id not in existing:
            existing.append(paper_id)
            added.append(paper_id)

    data = {"pushed": existing}
    fd, temporary_path = tempfile.mkstemp(prefix="pushed-", suffix=".json", dir=DATA_DIR)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, PUSHED_FILE)
    finally:
        if os.path.exists(temporary_path):
            os.unlink(temporary_path)

    print(f"Added {len(added)} paper(s); total pushed: {len(existing)}")


if __name__ == "__main__":
    main()
