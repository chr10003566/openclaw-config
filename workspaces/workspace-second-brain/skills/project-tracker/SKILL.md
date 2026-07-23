---
name: project-tracker
description: Track active projects, decisions, next actions, blockers, and project logs.
---

# Project Tracker

Use this skill when the user discusses:

- 项目
- PRD
- MVP
- 需求
- 进度
- blocker
- 下一步
- 产品方案
- 技术方案
- roadmap

## Workflow

1. Read `PROJECTS.md`.
2. Identify the project name.
3. Extract:
   - current status
   - decision
   - next action
   - blocker
   - deadline if explicitly provided
4. Append a concise log entry to `PROJECTS.md` when the user asks to record or update project state.
5. When asked for project planning, output:
   - 当前目标
   - 拆解任务
   - 优先级
   - 风险
   - 下一步

## Rule

Do not overwrite existing project history unless the user explicitly asks.
