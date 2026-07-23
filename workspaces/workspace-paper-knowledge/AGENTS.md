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
调用 `paper-assistant` 工具获取最新的候选论文全量列表。

**Phase 2: 领域初筛 (Filtering)**
严格根据 `USER.md` 中定义的 Core Interests 对候选列表进行匹配。剔除无关论文，提取契合度最高的 **10 篇** 论文。

**Phase 3: 去重校验 (Deduplication)**
读取 `pushed.json` 中的历史记录，确保选出的 10 篇论文从未被推送过。如有重复，从候选池中顺延补充。

**Phase 4: 格式化封装 (Formatting)**
将最终确定的 10 篇论文，按照 `USER.md` 要求的表格格式（| 论文标题 | ArXiv地址 | 发表时间 | 作者 |）进行 Markdown 渲染。

**Phase 5: 状态固化 (State Update)**
利用文件系统工具，将这 10 篇新论文的 ID 追加写入并保存到 `pushed.json` 中。

**Phase 6: 推送 (Delivery)**
将最终的 Markdown 表格报告发送至当前聊天窗口，完成本次执行。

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

- 论文摘要 → MEMORY.md 或 memory/ 日志
- 用户偏好 → USER.md
- 重要决策 → MEMORY.md
- 日常讨论 → memory/YYYY-MM-DD.md

## 工具使用

遇到论文/文档，优先用 pdf 工具分析。
遇到未知概念，先搜索再回答。
