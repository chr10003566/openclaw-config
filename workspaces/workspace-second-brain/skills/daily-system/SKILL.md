---
name: daily-system
description: Manage daily planning, habit tracking, accountability check-ins, and daily reviews for the user's Second Brain.
---

# Daily System

Use this skill for:

- 今日计划
- 今日复盘
- daily review
- 习惯打卡
- habit tracker
- accountability coach
- 明天安排
- 本周总结

## Scope

This skill belongs to second-brain.

It should not generate news morning briefs.
Morning Brief belongs to the news agent, not second-brain.

## Core Files

- DAILY.md: 每日计划、复盘、关键记录
- HABITS.md: 习惯列表和打卡记录
- PROJECTS.md: 项目推进情况
- INBOX.md: 待整理事项

## Habit Tracker Workflow

When the user reports habit progress:

1. Read HABITS.md.
2. Identify the date.
3. Identify habit names and completion status.
4. Append a dated entry to HABITS.md.
5. If blockers are mentioned, capture them.
6. Reply with:
   - 已记录
   - 今日完成情况
   - 风险/阻塞
   - 明日建议

## Daily Review Workflow

When the user asks for 今日复盘 / daily review:

1. Read DAILY.md and HABITS.md.
2. Summarize:
   - 完成了什么
   - 没完成什么
   - 原因
   - 明日调整
3. Append durable review notes to DAILY.md only when the user asks to save.

## Rules

- 不生成新闻晨报。
- 不编造日程、历史打卡或项目进展。
- 数据不足时，明确说明缺少什么。
- 输出简洁、结构化、可执行。
