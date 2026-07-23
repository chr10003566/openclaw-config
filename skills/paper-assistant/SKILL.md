---
# 固定元数据头（必须，AI 优先读取）
name: paper-assistant
description: 自动筛选并推荐自动驾驶与具身智能领域（涵盖 3D Detection, E2E, VLA 等）的高价值论文
version: 1.0.0
author: 崔昊人
permissions: 网络访问权限（用于获取论文数据）
---

# Paper Feed Skill

## 1. Description（技能详细说明）
Paper Feed 是一个自动化论文推荐 Skill，用于从最新论文池中筛选出 **自动驾驶以及具身智能方向** 的高价值论文，并生成结构化推荐内容。 该 Skill 可作为论文推送流水线的第一环，每天或定期推荐一篇值得阅读的研究论文。

## 2. When to use（触发场景）
- 当用户希望获取最新自动驾驶、具身智能或机器人控制方向的论文推荐时
- 当需要自动筛选论文池并避免重复推送时
- 当需要将推荐论文与精读、推送等其他 Skill 串联时

## 3. How to use（调用逻辑）

### 3.1 获取候选论文
运行脚本获取最新论文池：`python scripts/fetch_papers.py`
- 功能说明：从 OpenReview / arXiv 获取最新论文，输出 JSON 列表。

### 3.2 LLM 筛选论文
你现在是资深科研专家。请从以下论文 JSON 列表中筛选出一篇最符合『自动驾驶领域 & 具身智能领域』的论文。

【筛选论文】
从候选池中，判断每篇论文是否属于自动驾驶或具身智能方向。判断依据——看论文的核心贡献是什么：

  **属于本方向（选入）：**
  - 核心贡献是端到端自动驾驶规划（E2E Planning）或运动预测（Motion Prediction）
  - 核心贡献是 3D 目标检测（3D Object Detection）、占用网络（Occupancy Networks / Occ）或 3DGS 在场景重建中的应用
  - 核心贡献是视觉-语言-动作模型（VLA）、多模态大模型（VLM）在物理世界或机器人控制中的应用
  - 涉及自动驾驶/具身智能的世界模型（World Model）、扩散模型（Diffusion）生成或数据蒸馏（Distill）
  - 涉及强化学习（RL）在机器人策略迭代中的实际应用

  **不属于本方向（排除）：**
  - 仅讨论纯文本大模型（如纯 NLP 对话）、无物理实体交互的纯虚拟软件 Agent
  - 仅涉及传统非深度学习的车辆工程、机械硬件设计或交通流调度
  - 纯数学理论推导，不包含视觉感知、决策规划或具身控制的实际场景验证

对每篇候选论文，阅读标题和摘要后做出判断。不需要逐篇输出判断过程，只需筛选出符合条件的论文。

【选择一篇推荐】
从筛选后的论文中选一篇最值得阅读的进行推荐。优先策略：
1. **绝对优先**：优先选择尚未推送过的论文。
2. **机构优先**：优先选择来自顶级机构（如 Tesla, Waymo, Wayve, 理想, 华为诺亚方舟等）或视觉三大顶会（CVPR, ICCV, ECCV）的论文。
3. **同等条件下**：选择系统设计创新性更强、解决实际落地痛点（如端到端闭环）的论文。

【记录已推送】
选定论文后，将其 ID 追加到 `data/pushed.json`

【数据文件】
- `data/pushed.json`：已推送论文记录，格式为 `{"pushed": ["id1", "id2", ...]}`
- 如果文件不存在，脚本会自动创建

【约束】
- 只推送 2025 年 1 月 1 日之后的论文
- 论文池有限（约 400-500 篇），合理控制推送节奏
- OpenReview API 无需认证，arXiv API 无需认证，均为免费公开接口

### 3.3 输出结果
Skill 返回格式：

【推荐论文】
**标题**: {title}
**作者**: {authors}
**来源**: {venue}
**机构**: {organization}
**PDF**: {pdf_url}
【摘要】
{abstract}
【推荐理由】
{reason} (结合用户的关注点：如 3D detection, Occ, VLA 等，简述为何推荐这篇论文)

## Edge cases（边缘场景）
- 论文池中无符合条件的论文：Skill 可返回提示“当前论文池暂无符合自动驾驶/具身智能条件的论文”
- 重复论文：Skill 自动检测已推送记录，避免重复推送
- API 获取失败（OpenReview / arXiv）：Skill 返回提示“论文数据获取失败，请检查网络或接口状态”

## Pipeline Integration（与其他 Skill 的协作）
这个 skill 的输出是整个论文推送流水线的第一环：
- paper-assistant：推荐论文并输出标题与 PDF
- ljg-paper：接收 PDF 链接，执行精读 pipeline（拆论文、信息榨取、白话解释、费曼讲解、博导审稿）
- so-send-message：将精读结果推送到群聊
- 定时任务触发时，依次调用这三个 skill 即可完成全流程

## Data Files（数据文件说明）
- `data/pushed.json`：已推送论文记录，格式为 `{"pushed": ["id1", "id2", ...]}`
- 如果文件不存在，脚本会自动创建

## Constraints（约束条件）
- 仅推送 2025-01-01 之后论文
- 论文池约 400–500 篇
- OpenReview / arXiv API 均无需认证，免费公开接口

## Directory Structure（目录结构）
paper-assistant
├─ skill.md
├─ scripts
│  ├─ mark_pushed.py
│  └─ fetch_papers.py
└─ data
   └─ pushed.json