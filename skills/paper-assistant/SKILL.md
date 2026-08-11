---
name: paper-assistant
description: 检索、筛选、去重并批量推荐自动驾驶与具身智能论文，兼顾 arXiv 最新前沿和 OpenAlex 高影响论文。用于每日论文推送、论文 feed、最新论文或阶段性高质量论文推荐。
---

# Paper Assistant

## 目标

每天输出 10 篇论文，同时满足两组配额：

- 领域：自动驾驶 5 篇、具身智能 5 篇。
- 类型：最新前沿 6 篇、高影响回顾 4 篇。
- 每个领域固定选择 3 篇最新前沿和 2 篇高影响回顾。

## 执行流程

### 1. 获取候选

在本 Skill 目录运行：

```bash
python3 scripts/fetch_papers.py --limit 10 --max-results 300 --impact-per-query 100
```

脚本执行以下工作：

- 从 arXiv 获取最新候选，并按明确领域锚点过滤。
- 从 OpenAlex 获取发表 30–548 天、引用数大于 5 的候选。
- 用引用数、月均引用速度、FWCI 和同类引用百分位计算影响力分数。
- 对高影响候选执行严格标题领域校验，排除只在摘要中泛提目标领域的通用论文。
- 用 OpenAlex 作者关系补充 `institutions`；没有可靠结果时保留空数组，不推测机构。
- 将 arXiv `v1`、`v2` 等版本归一为同一论文。
- 读取 `data/pushed.json`，按推荐类型分别去重。

RL、Diffusion、VLM、World Model 等仅作为方法加分项，不能单独证明论文属于目标领域。

### 2. 校验配额

正常结果必须满足：

- 总数 10；自动驾驶 5、具身智能 5。
- `feed_track=latest` 为 6；`feed_track=high_impact` 为 4。
- 每个领域分别为 3 篇最新前沿、2 篇高影响回顾。

如果候选不足，先将 `--max-results` 扩大到 500 后重试。某一类型不足时，脚本可用另一类型补齐领域和总数，但必须按真实 `recommendation_type` 标注，并在推送开头说明配额偏差；不得把补位论文伪称为高影响论文，也不得用无目标领域场景的通用 AI 论文凑数。

### 3. 生成飞书文档内容

为每篇论文整理以下字段：

- 领域：根据 `selected_domain` 写“自动驾驶”或“具身智能”。
- 论文标题：直接使用 `title`。
- ArXiv：直接使用 `url`。
- 发表时间：直接使用 `published`。
- 作者：连接 `authors`，不得删改姓名。
- 机构：优先连接 `institutions`；数组为空时读取结果中的 `pdf`，只检查论文首页作者与 affiliation 区域并提取明确列出的机构。PDF 首页仍未明确列出或读取失败时写“未核验到机构”，不得根据作者姓名、邮箱域名或常识猜测。
- 摘要简介：只依据 `abstract` 写 1–2 句中文概括。
- 一句话总结：严格使用“针对什么问题 + 用什么方式解决”的结构，控制为一句中文，不编造实验结论。

### 4. 创建飞书文档

完整读取 `feishu-doc` Skill，并使用 `feishu_doc` 创建当天的新文档。标题使用：

```text
自动驾驶与具身智能论文日报｜YYYY-MM-DD
```

按以下顺序调用工具：

1. `create`：创建文档并设置 `grant_to_requester: true`。
2. `write`：写入日期、总数、领域配额、最新/高影响配额和“最新前沿（6 篇）”标题。
3. `create_table_with_values`：创建最新前沿表格，表头固定为 `领域 / 论文标题 / ArXiv / 发表时间 / 作者 / 机构 / 摘要简介 / 一句话总结`。
4. `append`：追加“高影响回顾（4 篇）”标题。
5. `create_table_with_values`：用相同表头创建高影响表格。
6. `append`：逐篇追加高影响论文的 `selection_reason`，标题为“高影响入选依据”。
7. `list_blocks`：确认存在两张表，表格行数分别等于对应论文数加一行表头。

Markdown 表格不能直接写入飞书文档，必须使用 `create_table_with_values` 创建原生 Docx 表格。

### 5. 发送链接后提交状态

在聊天中只发送一条简短消息，包含文档链接和四个计数；不要再粘贴完整论文表格。确认文档创建、表格校验、用户编辑权限和链接消息发送均成功后，再一次性提交本批全部 ID：

```bash
python3 scripts/mark_push.py \
  --latest <latest-id1> <latest-id2> <latest-id3> <latest-id4> <latest-id5> <latest-id6> \
  --high-impact <impact-id1> <impact-id2> <impact-id3> <impact-id4>
```

禁止在发送前写入状态、逐篇提交或在 `MEMORY.md` 维护另一份论文 ID 清单。

飞书文档创建、写入、校验、授权或链接发送任一步失败时，不得写入推送状态；报告真实错误并保留候选供重试。

同一论文在 `latest` 轨道推送后，发表至少 30 天且达到影响力门槛时，允许在 `high_impact` 轨道再推荐一次；同一轨道内不得重复。

## 数据与异常

- `data/pushed.json`：schema v2 分轨去重状态，并保留 `pushed` 并集用于兼容。
- `scripts/fetch_papers.py`：检索、过滤、影响力评分、去重和配额选择。
- `scripts/mark_push.py`：发送成功后的批量原子提交与旧状态迁移。
- arXiv 失败时报告真实错误，不得凭模型记忆生成论文。
- OpenAlex 失败或高影响候选不足时如实说明，并将补位论文继续标为“最新前沿”。
- OpenAlex 机构信息缺失时只读取论文 PDF 首页的明确 affiliation；仍缺失时写“未核验到机构”，不得从作者姓名、邮箱域名或常识推断。
- 飞书文档使用原生表格；聊天窗口只交付文档链接和数量摘要。
- `pushed.json` 损坏时停止推送并报告。

用户提供具体 arXiv ID 或 PDF 并要求精读时，转交 `ljg-paper`，不要执行每日批量推荐流程。
