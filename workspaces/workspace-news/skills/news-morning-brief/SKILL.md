---
name: news-morning-brief
description: Generate source-linked Chinese briefs for current Chinese and international politics, geopolitical conflicts, embodied-intelligence companies, and autonomous-driving companies. Use for daily 08:00 political briefings, daily 10:00 robotics/autonomy intelligence, morning briefs, company tracking, technical-route updates, commercialization signals, and breaking-news follow-ups. Do not use for academic-paper recommendations.
---

# News Morning Brief

Produce one of two brief types: `politics` or `industry`. Read `NEWS_SOURCES.md` for the relevant watchlist and `MORNING_BRIEF.md` for the output contract.

## Workflow

1. Determine the brief type from the request. Do not merge the two scheduled briefs.
2. Run the local collector from the news workspace:

   `python3 skills/news-morning-brief/scripts/fetch_news_brief.py --mode <politics|industry> --hours 48 --limit 30`

3. Search the web for the highest-priority query groups in `NEWS_SOURCES.md`. RSS provides broad discovery; targeted search fills the most important gaps.
4. Prefer developments from the last 24 hours. Use the previous 48 hours only for significant stories not yet reported or for necessary context.
5. Open the strongest results. Verify consequential or disputed claims against two independent reliable sources; include an official/primary source when available.
6. Rank by impact, freshness, evidence quality, novelty, and relevance to the user's watchlist.
7. Write the corresponding template from `MORNING_BRIEF.md` with direct source links.

## Time and Retrieval Budget

- Finish a scheduled brief within 6 minutes. Reserve the final 90 seconds for writing.
- Use at most 5 search calls and 8 page fetches per brief. Combine related companies/topics in one query where practical.
- Do not retry a failed or empty search/fetch more than once. Continue from RSS and other successful sources.
- Tool failure is never the final answer. Always produce the best source-linked brief possible from successful retrievals.
- A direct RSS article link and feed summary are sufficient for ordinary items. Spend page fetches and double-source checks on the most consequential 3-5 claims.

## Retrieval Rules

- For `politics`, prioritize combined searches for: China domestic/foreign policy; Middle East and Iran/US/Israel; Russia/Ukraine; EU policy/diplomacy; and other global developments. Do not let one conflict crowd out all other regions.
- For `industry`, prioritize combined searches for: core embodied companies; core autonomous-driving companies; technical routes; and deployment/safety/regulation/financing signals. Do not search every company individually when it has no RSS or search signal that day.
- Query in both Chinese and English where useful. Use company aliases and product/model names.
- Treat company blogs, filings, regulator notices, repositories, technical reports, and conference talks as primary evidence. Use major news outlets to add independent context.
- Do not infer that a demo is mass production, an order is delivered revenue, a pilot is commercial scale, or assisted driving is driverless operation.
- Mark unconfirmed claims as `待确认`. Exclude rumors with no credible attribution.
- Deduplicate syndicated reports and repeated announcements. If there are fewer high-quality developments, send a shorter brief and say `今日无更多高置信增量`; never pad with old or low-value items.
- Never fabricate dates, figures, quotes, links, technical details, or source agreement.
- Keep papers out of this skill; send paper discovery to `ai-knowledge`.

## Continuity

Compare with recent brief context when available. Label materially new facts as `新增`, ongoing but unchanged items as `延续`, and corrections as `更正`. Track what changed, not merely what remains in the headlines.
