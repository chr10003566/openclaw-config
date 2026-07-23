---
name: news-morning-brief
description: Generate a custom morning brief from fixed RSS/direct news sources. Focus on AI news, products, startups, and market opportunities. Do not handle papers.
---

# News Morning Brief

Use this skill when the user asks for:

- 晨报
- morning brief
- 今日新闻
- 今日 AI 动态
- 产品市场简报
- 创业动态
- 市场机会
- custom morning brief

## Scope

This skill belongs to the news agent.

It handles:

- AI news
- AI product updates
- startup and market signals
- commercial opportunities
- technology industry trends

It does not handle:

- papers
- arXiv
- HuggingFace Papers
- paper research discovery
- habit tracking
- second-brain review

If the user asks for papers, tell them to use ai-knowledge.

## Required Files

- NEWS_SOURCES.md
- MORNING_BRIEF.md
- scripts/fetch_news_brief.py

All files are located in this skill directory.

## Primary Workflow

1. Read NEWS_SOURCES.md.
2. Read MORNING_BRIEF.md.
3. Run the local RSS fetcher from the news workspace:

   python3 skills/news-morning-brief/scripts/fetch_news_brief.py

4. Use the returned JSON items to generate the brief.
5. Do not call SearXNG unless the user explicitly says “使用搜索兜底”.
6. If RSS returns items, do not complain about search timeout.
7. If RSS fails, report the failed source and generate a limited brief.

## Output Structure

### 今日晨报

#### 1. 今日重点

#### 2. AI 新闻 / 产品动态

#### 3. 创业与商业化机会

#### 4. 值得继续跟进

#### 5. 今日建议

## Hard Rules

- 默认禁止使用 SearXNG。
- 不要说“上游搜索引擎超时”，除非用户明确要求搜索兜底。
- 不要提 HuggingFace Daily。
- 不要包含论文动态。
- 不要编造新闻。
- 每条新闻尽量说明：
  - 发生了什么
  - 为什么值得关注
  - 对用户有什么启发
