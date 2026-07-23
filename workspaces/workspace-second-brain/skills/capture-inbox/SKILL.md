---
name: capture-inbox
description: Capture ideas, tasks, links, and raw notes into the Second Brain inbox.
---

# Capture Inbox

Use this skill when the user says things like:

- 记一下
- 记录一下
- 帮我存一下
- 这个想法先放到 inbox
- 之后提醒我整理
- 收集这个链接/观点/任务

## Workflow

1. Extract the user's raw input.
2. Classify it as one of:
   - idea
   - task
   - link
   - question
   - research
   - project
   - habit
   - other
3. Append it to `INBOX.md` with:
   - timestamp
   - category
   - original text
   - suggested next action
4. If the item clearly belongs to DAILY.md, PROJECTS.md, or RESEARCH.md, mention where it should be moved later.
5. Do not invent missing details.
6. Do not store secrets, API keys, passwords, tokens, cookies, App Secrets, or private credentials.

## Output style

Reply with:

- 已记录
- 分类
- 下一步建议
