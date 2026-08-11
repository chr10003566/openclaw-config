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
python3 /home/ubuntu/.openclaw/skills/paper-assistant/scripts/fetch_papers.py --limit 10 --max-results 300 --impact-per-query 100
```

脚本已经完成 arXiv 最新候选检索、OpenAlex 影响力检索、领域锚点过滤、版本归一化和分轨去重。不得改用 `python`；当前环境使用 `python3`。

**Phase 2: 领域初筛 (Filtering)**
严格限定为自动驾驶与具身智能。默认矩阵为：每个领域 3 篇“最新前沿”加 2 篇“高影响回顾”，合计自动驾驶 5 篇、具身智能 5 篇以及最新 6 篇、高影响 4 篇。高影响论文必须有脚本返回的 OpenAlex 引用、引用速度、FWCI 或百分位证据；仅含 RL、Diffusion、VLM、World Model 等通用方法词而没有目标领域应用场景的论文不得入选。

**Phase 3: 去重校验 (Deduplication)**
`/home/ubuntu/.openclaw/skills/paper-assistant/data/pushed.json` 是已推送状态的唯一事实源。脚本按 `latest` 与 `high_impact` 分轨去重；仍需检查本批 10 个 `canonical_id` 唯一。同一论文可先作为最新论文推送，并在至少 30 天后达到高影响门槛时作为高影响论文再推送一次，但同一轨道内不得重复。不要从 `MEMORY.md` 推断已推送记录，也不要在其中复制论文 ID 表。

**Phase 4: 数量校验 (Count Gate)**
只要脚本返回 10 篇，就必须完整推送 10 篇，不得自行缩减。如果少于 10 篇，先以 `--max-results 500` 重试。检查日志是否达到 `latest=6 high_impact=4 driving=5 embodied=5`；若脚本因候选不足自动补位，必须按结果中的真实推荐类型展示并在开头说明配额偏差，不能把补位论文标成高影响论文。

**Phase 5: 字段封装 (Formatting)**
为每篇论文准备 `领域、论文标题、ArXiv、发表时间、作者、机构、摘要简介、一句话总结` 八个字段：

- 标题、ArXiv、日期、作者直接取脚本字段，不得编造。
- 机构优先使用脚本返回的 `institutions`。为空时通过论文 `pdf` 链接只读取首页作者与 affiliation 区域，提取明确列出的机构并去重；首页仍未明确列出或 PDF 读取失败时写“未核验到机构”。不得根据作者姓名、邮箱域名或常识猜测作者单位。
- 摘要简介只依据 `abstract` 写 1–2 句中文概括。
- 一句话总结必须同时回答“解决什么问题”和“用什么方式解决”，建议句式为“针对……问题，论文通过……实现/提升……”。不得凭空补实验指标。

**Phase 6: 创建飞书文档 (Feishu Doc)**
完整读取 `feishu-doc` Skill，调用 `feishu_doc`，不得把长表直接作为聊天消息发送：

1. 使用 `create` 创建 `自动驾驶与具身智能论文日报｜YYYY-MM-DD`，传入 `grant_to_requester: true`。
2. 使用 `write` 写入日报日期、总数以及 `自动驾驶/具身智能、最新/高影响` 数量摘要，并写入“最新前沿（N 篇）”标题。
3. 使用 `create_table_with_values` 创建最新前沿原生表格，表头固定为 `领域 / 论文标题 / ArXiv / 发表时间 / 作者 / 机构 / 摘要简介 / 一句话总结`；`row_size=N+1`、`column_size=8`。
4. 使用 `append` 追加“高影响回顾（M 篇）”标题，再用 `create_table_with_values` 创建第二张同结构表格。
5. 使用 `append` 添加“高影响入选依据”，逐篇写入脚本的 `selection_reason`。
6. 使用 `list_blocks` 验证两张表均存在、行数正确；同时检查创建结果中的 `requester_permission_added`。不要用 Markdown 表格代替原生表格。

任一步失败都不得把不完整文档当作成功交付，也不得更新 `pushed.json`。

**Phase 7: 链接交付 (Delivery)**
通过当前飞书会话只发送一条简短消息：文档链接 + 总数 + 自动驾驶/具身智能数量 + 最新/高影响数量。不要在聊天里重复粘贴十篇论文内容。确认消息工具返回发送成功。

**Phase 8: 状态固化 (State Update)**
只有文档创建、内容校验、权限授予和链接消息发送全部成功后，才用一次命令批量提交本次全部 ID：

```bash
python3 /home/ubuntu/.openclaw/skills/paper-assistant/scripts/mark_push.py \
  --latest <6个最新论文ID> \
  --high-impact <4个高影响论文ID>
```

不得在发送前写入状态，不得逐篇调用。脚本会将版本号归一化并原子更新两个轨道；如实际发生补位，按每篇 JSON 中的 `feed_track` 分组提交，而不是机械假定 6+4。

**Phase 9: 日志 (Daily Log)**
在 `memory/YYYY-MM-DD.md` 只记录“文档链接、推送数量、两个领域数量、两种推荐类型数量”等执行摘要；不要复制全量去重 ID。论文报告可保存到 `papers/`。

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
