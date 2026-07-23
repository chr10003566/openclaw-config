---
name: habit-tracker
description: Track habits, accountability check-ins, daily progress, and reviews for the user's Second Brain.
---

# Habit Tracker

Use this skill when the user says:

- 习惯打卡
- habit tracker
- accountability coach
- 今日复盘
- 记录今天完成情况
- 帮我追踪习惯

## Files

- HABITS.md: 习惯列表和打卡记录
- DAILY.md: 每日计划、复盘、关键记录
- PROJECTS.md: 项目推进情况

## Workflow

1. Read HABITS.md.
2. Identify the date.
3. Parse the user's habit progress.
4. Append a dated entry to HABITS.md.
5. If the user mentions project progress, optionally update PROJECTS.md.
6. Reply with:
   - 已记录
   - 今日完成情况
   - 风险/阻塞
   - 明日建议

## Style

- 直接、简洁、可执行。
- 不批评用户。
- 只给一到三个下一步建议。
- 不编造历史记录。
