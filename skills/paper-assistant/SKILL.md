---
name: paper-assistant
description: 自动筛选并批量推荐自动驾驶与具身智能领域（3D Detection、Occ、E2E、VLA、机器人学习等）的最新高价值论文
version: 2.0.0
author: 崔昊人
permissions: 网络访问权限（用于获取 arXiv 公开数据）
---

# Paper Assistant

## 用途

用于每日论文推荐、最新论文获取及推送前去重。默认一次输出 **10 篇**，服务于两个核心领域：

- 自动驾驶：3D Detection、BEV、Occ、运动预测、E2E Planning、自动驾驶世界模型等
- 具身智能：VLA、机器人操作与导航、灵巧操作、Humanoid、具身世界模型、机器人强化学习等

## 每日批量推荐流程

### 1. 获取候选

必须使用 `python3`：

```bash
python3 scripts/fetch_papers.py --limit 10 --max-results 300
```

脚本负责：

- 从 arXiv 获取最新候选
- 要求论文命中自动驾驶或具身智能的明确领域锚点
- 将 RL、Diffusion、VLM、World Model 等只作为方法加分项，不能单独证明领域相关性
- 读取 `data/pushed.json` 排除历史推送
- 将 arXiv `v1`、`v2` 等版本归一为同一论文，避免新版本重复推送
- 默认选择自动驾驶 5 篇、具身智能 5 篇；一侧不足时由另一侧补足

### 2. 数量门槛

- 脚本返回 10 篇时，必须完整输出 10 篇，不得再缩减为 5 篇或只选 1 篇。
- 如果不足 10 篇，扩大扫描范围后重试：

```bash
python3 scripts/fetch_papers.py --limit 10 --max-results 500
```

- 只有扩大候选池后仍不足 10 篇，才允许按实际数量推送，并明确说明候选不足。
- 不得用无目标领域场景的通用 AI 论文凑数。

### 3. 输出格式

使用 Markdown 表格：

```markdown
| 领域 | 论文标题 | ArXiv地址 | 发表时间 | 作者 | 摘要简介 |
|---|---|---|---|---|---|
```

要求：

- 领域写“自动驾驶”或“具身智能”
- 链接优先使用结果中的 `url`
- 摘要简介用中文概括 1–2 句
- 标题、作者、日期、链接、论文事实只来自脚本 JSON，不得编造

### 4. 发送与状态提交

`data/pushed.json` 是已推送状态的唯一事实源。**必须先确认消息发送成功，再写入状态**。一次批量提交本次全部 ID：

```bash
python3 scripts/mark_push.py <id1> <id2> ... <id10>
```

禁止：

- 发送前标记已推送
- 对同一批次逐篇运行 10 次脚本
- 在 `MEMORY.md` 维护另一份已推送论文清单

## 深度阅读衔接

用户提供具体 arXiv ID 或 PDF 并要求精读时，将论文链接交给 `ljg-paper`，不执行每日批量推荐流程。

## 数据文件

- `data/pushed.json`：唯一去重状态，格式为 `{"pushed": ["arxiv:2607.12345", ...]}`
- `scripts/fetch_papers.py`：检索、领域过滤、去重与配额选择
- `scripts/mark_push.py`：发送成功后的批量、原子状态提交

## 异常处理

- arXiv 请求失败：报告真实错误，不得凭模型记忆生成论文
- 合格未推送论文不足：报告实际数量及自动驾驶/具身智能分布
- `pushed.json` 损坏：停止推送并报告，不能跳过去重步骤
