# TOOLS.md - Local Notes

## 论文处理

- PDF 分析：用 `pdf` 工具
- 网页内容：用 `web_fetch`

## 知识库

- 论文笔记：保存在 workspace 内
- 重要摘要：写入 MEMORY.md
- 已推送去重状态：只读取 `~/.openclaw/skills/paper-assistant/data/pushed.json`
- 实时候选：arXiv API；高影响候选与引用指标：OpenAlex Works API
- 高影响证据：引用数、按论文月龄归一的月均引用速度、FWCI、同类引用百分位
- 作者机构：优先使用 OpenAlex `authorships.institutions`；缺失时用 PDF 工具只读取首页 affiliation，仍缺失不推断
- 去重状态按 `latest` / `high_impact` 分轨；跨轨允许一次，同轨禁止重复
- `MEMORY.md` 不再维护已推送论文清单，避免双份记录漂移

## 飞书交付

- `feishu-doc` Skill 与 `feishu_doc` 工具已启用。
- 使用 `create` + `grant_to_requester: true` 创建日报文档。
- 使用 `create_table_with_values` 创建两张原生表格；Markdown 表格不受支持。
- 使用 `list_blocks` 校验表格后，只在会话中发送文档链接。
- 文档写入、表格校验、用户授权或链接发送失败时，不更新 `pushed.json`。

---

_这个 workspace 的工具配置_。
