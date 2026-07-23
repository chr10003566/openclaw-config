#!/usr/bin/env python3
"""
paper-assistant: 从 OpenReview 和 arXiv 获取自动驾驶与具身智能相关论文
包含：细分领域关键字打分、顶级机构加权、2025-2026 时间过滤
输出 JSON 格式的候选论文列表，按推荐度 (score) 降序排列
"""

import json
import os
import sys
import urllib.request
import xml.etree.ElementTree as ET
import re

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SCRIPT_DIR, "..", "data")
PUSHED_FILE = os.path.join(DATA_DIR, "pushed.json")

# --- 核心打分配置字典 ---

# 1. 细分方向关键字 (小写，用于正则匹配) - 每个命中加 10 分
TARGET_KEYWORDS = [
    "2d object detection", "3d object detection", "motion prediction",
    "diffusion", "end-to-end", "end2end", "reinforcement learning",
    "distill", "vla", "vlm", "vln", "world model", "occupancy", 
    "3dgs", "gaussian splatting"
]

# 2. 高优机构/实验室关键字 (小写，用于正则匹配) - 每个命中加 50 分
TARGET_INSTITUTIONS = [
    "tesla", "waymo", "wayve", "li auto", "horizon robotics", 
    "xpeng", "huawei noah", "thinklab", "opendrivelab", "hust vision lab"
]

# API endpoints
OPENREVIEW_SEARCH = "https://api2.openreview.net/notes/search"
ARXIV_API = "https://export.arxiv.org/api/query"

# # 基础查询，确保能命中大盘，后续用本地逻辑精细打分过滤
# ARXIV_BASE_QUERY = "all:%22autonomous+driving%22+OR+all:%22embodied+ai%22+OR+all:%22world+model%22+OR+all:%22object+detection%22"

# 将原本单行的 ARXIV_BASE_QUERY 替换为这几行：

# 定义核心锚点大类（第一道网：负责把相关领域的论文都捞回来）
BASE_TERMS = [
    "%22autonomous+driving%22", 
    "%22embodied+ai%22", 
    "%22world+model%22", 
    "%22object+detection%22",
    "%22vision-language+model%22", # 增加 VLM 大类
    "%22reinforcement+learning%22", # 增加 RL 大类
    "%22robotics%22",               # 增加机器人大类
    "%22end-to-end+autonomous%22"   # 增加端到端大类
]

# 动态拼接成 arXiv 要求的 OR 格式
ARXIV_BASE_QUERY = "+OR+".join([f"all:{term}" for term in BASE_TERMS])


CONFERENCES = [
    {"group": "ICLR.cc/2026/Conference", "label": "ICLR 2026"},
    {"group": "NeurIPS.cc/2025/Conference", "label": "NeurIPS 2025"},
]

def load_pushed():
    if not os.path.exists(PUSHED_FILE):
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(PUSHED_FILE, "w") as f:
            json.dump({"pushed": []}, f)
        return set()
    with open(PUSHED_FILE, "r") as f:
        data = json.load(f)
    return set(data.get("pushed", []))

def calculate_score(text_block):
    """
    根据给定的文本（标题+摘要+评论），计算推荐分数并提取匹配到的原因
    """
    text_lower = text_block.lower()
    score = 0
    matched_tags = []

    # 匹配细分领域
    for kw in TARGET_KEYWORDS:
        if kw in text_lower:
            score += 10
            matched_tags.append(kw)

    # 匹配顶级机构
    for inst in TARGET_INSTITUTIONS:
        if inst in text_lower:
            score += 50
            matched_tags.append(f"⭐ {inst.title()}")

    return score, list(set(matched_tags))

def fetch_openreview(group, label, limit=50):
    url = f"{OPENREVIEW_SEARCH}?query=autonomous+driving&group={group}&limit={limit}"
    # 这里为了简便略去了网络请求的完整 try-catch，请参考你原版的写法
    try:
        req = urllib.request.Request(url)
        req.add_header("User-Agent", "paper-assistant/2.0")
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode())
    except Exception as e:
        print(f"[WARN] Failed to fetch {label}: {e}", file=sys.stderr)
        return []

    papers = []
    for note in data.get("notes", []):
        fc = note.get("forumContent", {})
        if not fc: continue

        venue_val = str(fc.get("venue", {}).get("value", ""))
        if "Rejected" in venue_val: continue

        title_val = str(fc.get("title", {}).get("value", ""))
        abstract_val = str(fc.get("abstract", {}).get("value", ""))
        authors_val = fc.get("authors", {}).get("value", [])
        forum_id = note.get("forum", note.get("id", ""))

        # OpenReview 打分评估
        search_text = f"{title_val} {abstract_val}"
        score, matched_tags = calculate_score(search_text)

        # 如果你希望过滤掉完全不包含关键词的论文，可以取消下面这行的注释
        # if score == 0: continue 

        papers.append({
            "id": f"openreview:{forum_id}",
            "title": title_val,
            "authors": authors_val,
            "abstract": abstract_val,
            "pdf": f"https://openreview.net/pdf?id={forum_id}",
            "venue": venue_val,
            "source": label,
            "score": score,
            "tags": matched_tags
        })
    return papers

def fetch_arxiv(max_results=200):
    """Fetch recent papers from arXiv (2025-2026)."""
    url = f"{ARXIV_API}?search_query={ARXIV_BASE_QUERY}&sortBy=submittedDate&sortOrder=descending&max_results={max_results}"
    try:
        req = urllib.request.Request(url)
        req.add_header("User-Agent", "paper-assistant/2.0")
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read().decode()
    except Exception as e:
        print(f"[WARN] Failed to fetch arXiv: {e}", file=sys.stderr)
        return []

    ns = {"a": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
    root = ET.fromstring(data)

    papers = []
    for entry in root.findall("a:entry", ns):
        published = entry.find("a:published", ns).text[:10]

        # 严格过滤 2025 年及以后的论文
        if published < "2025-01-01":
            continue

        title = entry.find("a:title", ns).text.strip().replace("\n", " ")
        summary = entry.find("a:summary", ns).text.strip().replace("\n", " ")
        arxiv_id = entry.find("a:id", ns).text
        arxiv_short = arxiv_id.split("/abs/")[-1] if "/abs/" in arxiv_id else arxiv_id

        # 提取 arxiv:comment，这里经常藏着机构信息 (例如: "Accepted to CVPR 2026. Code at github. Work done at Waymo.")
        comment_el = entry.find("arxiv:comment", ns)
        comment = comment_el.text if comment_el is not None else ""

        authors = [name.text for author in entry.findall("a:author", ns) for name in [author.find("a:name", ns)] if name is not None]

        # 核心：将标题、摘要、评论拼接起来进行全局扫描打分
        search_text = f"{title} {summary} {comment}"
        score, matched_tags = calculate_score(search_text)

        # 过滤策略：如果完全不匹配我们的关键词和机构（得分为0），则直接丢弃，不占用大模型 Token
        if score == 0:
            continue

        papers.append({
            "id": f"arxiv:{arxiv_short}",
            "title": title,
            "authors": authors,
            "abstract": summary,
            "pdf": f"https://arxiv.org/pdf/{arxiv_short}",
            "venue": "arXiv preprint",
            "source": f"arXiv {published}",
            "score": score,
            "tags": matched_tags
        })
    return papers

def main():
    pushed = load_pushed()
    all_papers = []

    # 1. 抓取 OpenReview (可选，如果你只需要arxiv可以注释掉)
    # for conf in CONFERENCES:
    #     papers = fetch_openreview(conf["group"], conf["label"])
    #     all_papers.extend(papers)

    # 2. 抓取 arXiv
    arxiv_papers = fetch_arxiv()
    all_papers.extend(arxiv_papers)

    # 3. 按标题去重
    seen_titles = set()
    unique_papers = []
    for p in all_papers:
        t = p["title"].lower().strip()
        if t not in seen_titles:
            seen_titles.add(t)
            unique_papers.append(p)

    # 4. 过滤已推送
    candidates = [p for p in unique_papers if p["id"] not in pushed]

    # 5. 按照 Score (推荐度) 降序排列，保证最相关的顶级机构论文排在最前面
    candidates.sort(key=lambda x: x["score"], reverse=True)

    # 取 Top 10，防止推送太多导致大模型处理超时或飞书消息截断
    final_candidates = candidates[:10]

    print(f"[INFO] Fetched candidates: {len(candidates)}, Outputting Top 10 based on Relevance Score.", file=sys.stderr)

    # 输出为 JSON
    json.dump(final_candidates, sys.stdout, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()