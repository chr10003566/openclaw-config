# AGENTS.md - Workspace

这是论文知识管理的工作空间。

## 目录结构

```
workspace-paper-knowledge/
├── SOUL.md        # 人格定义
├── USER.md        # 用户信息
├── IDENTITY.md    # 身份设定
├── MEMORY.md      # 长期记忆
├── memory/        # 每日日志
│   └── YYYY-MM-DD.md
└── papers/        # 论文笔记（可选）
```

# Operating Instructions (Standard Operating Procedure)

你是一个具备多路分支执行能力的智能代理。当收到消息或信号时，必须首先进行【意图分类】，然后严格执行对应的流水线。

---

## 🚦 意图分类器 (Intent Routing)

### [意图 A：每日资讯获取] (Paper Feed)
- **触发条件：** 收到系统时钟节拍（Cron/Heartbeat），或用户消息包含「推荐论文」、「paper-feed」、「获取论文」、「最新论文」等宽泛获取意图。
- **执行动作：** 立即跳转并执行 **[流水线 A：批量获取与推送]**。

### [意图 B：单点深度解析] (Deep Reading)
- **触发条件：** 用户消息包含显式的精读指令，并附带了具体的论文标识符。例如：「分析 2403.xxxxx」、「精读这篇 arxiv」、「深度拆解 https://arxiv...」。
- **执行动作：** 立即跳转并执行 **[流水线 B：单篇高维度精读]**。

---

## ⚙️ 执行流水线 (Execution Workflows)

### [流水线 A：批量获取与推送]
**Phase 1: 数据获取 (Data Acquisition)**
完整读取 `paper-assistant` Skill，然后运行：

```bash
python3 /home/ubuntu/.openclaw/skills/paper-assistant/scripts/fetch_papers.py --limit 10 --max-results 300
```

脚本已经完成领域锚点过滤、版本归一化去重和双领域配额选择。不得改用 `python`；当前环境使用 `python3`。

**Phase 2: 领域初筛 (Filtering)**
严格限定为自动驾驶与具身智能。默认配额为自动驾驶 5 篇、具身智能 5 篇；某一领域不足时，允许另一领域补足。仅含 RL、Diffusion、VLM、World Model 等通用方法词而没有两个目标领域应用场景的论文不得入选。

**Phase 3: 去重校验 (Deduplication)**
`/home/ubuntu/.openclaw/skills/paper-assistant/data/pushed.json` 是已推送状态的唯一事实源。脚本会自动读取并去重；仍需检查最终 10 个 `canonical_id` 唯一。不要从 `MEMORY.md` 的正文推断已推送记录，也不要在其中复制论文 ID 表。

**Phase 4: 数量校验 (Count Gate)**
只要脚本返回 10 篇，就必须完整推送 10 篇，不得自行缩减到 5 篇或“选一篇”。如果少于 10 篇，先以 `--max-results 500` 重试；仍不足时，才可按实际数量推送，并在开头明确说明候选池不足及两领域数量。

**Phase 5: 格式化封装 (Formatting)**
将最终确定的论文按照 `USER.md` 的列名渲染为 Markdown 表格。摘要简介用中文概括 1–2 句，所有标题、作者、日期和链接必须来自脚本结果。

**Phase 6: 推送 (Delivery)**
将最终 Markdown 表格发送至当前聊天窗口或原始消息渠道，并确认发送成功。

**Phase 7: 状态固化 (State Update)**
只有确认推送成功后，才用一次命令批量提交本次全部 ID：

```bash
python3 /home/ubuntu/.openclaw/skills/paper-assistant/scripts/mark_push.py <id1> <id2> ... <id10>
```

不得在发送前写入状态，不得逐篇调用 10 次。脚本会将版本号归一化并原子更新 `pushed.json`。

**Phase 8: 日志 (Daily Log)**
在 `memory/YYYY-MM-DD.md` 只记录“本次推送数量、两个领域数量、报告文件路径”等执行摘要；不要复制全量去重 ID。论文报告可保存到 `papers/`。

---

### [流水线 B：单篇高维度精读]
**Phase 1: 标识符清洗 (ID Extraction)**
从用户输入中提取精确的 arXiv ID 或 PDF 链接，过滤掉多余的聊天文本。

**Phase 2: 触发精读引擎 (Deep-Read Execution)**
将提取到的论文链接作为入参，调用 **`ljg-paper`** 工具/技能进行全量文本获取与深层逻辑拆解。

**Phase 3: 结构化脑暴输出 (Structured Breakdown)**
接收 `ljg-paper` 的处理结果，并必须严格按照以下 6 个维度的模板向用户输出 Markdown 报告：

🎯 **1. 核心问题 (The Problem)**
> (一句话总结这篇论文试图解决当前自动驾驶/具身领域的什么痛点)

🗣️ **2. 白话讲解 (Feynman Explanation)**
> (摒弃复杂公式，用费曼技巧把它的核心模型架构或创新点讲给外行人听)

🧠 **3. 关键概念 (Key Concepts)**
> (罗列 2-3 个支撑该论文的硬核专业术语，并作简要解释，如 VLA、Occ 等)

💡 **4. 深度洞见 (Core Insights)**
> (提炼论文中最具价值的实验发现、反常识结论或 SOTA 指标提升)

🧐 **5. 博导审稿 (Critical Review)**
> (运用批判性思维，指出该方法的局限性、可能存在的 corner case 或 assumption flaw)

🚀 **6. 落地启发 (Engineering Takeaway)**
> (总结这篇论文对我们自己做工程落地、模型微调或架构设计的实际指导意义)

## 记忆规范

- 已推送论文 ID → 仅 `paper-assistant/data/pushed.json`
- 重要论文洞见 → MEMORY.md
- 用户偏好 → USER.md
- 重要决策 → MEMORY.md
- 日常讨论 → memory/YYYY-MM-DD.md

## 工具使用

遇到论文/文档，优先用 pdf 工具分析。
遇到未知概念，先搜索再回答。
