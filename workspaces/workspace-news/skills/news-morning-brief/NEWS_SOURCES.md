# News Sources

## Scope

news agent 只负责：

- AI 新闻
- 产品动态
- 市场机会
- 创业公司动态
- 科技行业趋势

news agent 不负责：

- 论文推荐
- arXiv
- HuggingFace Papers
- 论文精读
- habit tracker
- second-brain 个人复盘

论文相关内容交给 ai-knowledge agent。

## Primary Sources

### 1. 36Kr RSS

- URL: https://www.36kr.com/feed
- Type: RSS
- Status: available
- Purpose:
  - 中文 AI 产品动态
  - 创业公司
  - 商业化机会
  - 融资与市场趋势

### 2. TechCrunch AI RSS

- URL: https://techcrunch.com/category/artificial-intelligence/feed/
- Type: RSS
- Status: available
- Purpose:
  - 海外 AI 产品动态
  - Startup
  - AI 公司与融资
  - 产品发布

## Backup Source

### SearXNG

- URL: http://127.0.0.1:8888
- Type: fallback search only
- Rule:
  - 默认不要使用 SearXNG。
  - 只有用户明确说“使用搜索兜底”时才使用。
  - 如果 RSS 已经返回内容，不要再调用 SearXNG。

## Excluded Sources

- arXiv：交给 ai-knowledge
- HuggingFace Papers：交给 ai-knowledge
- Papers with Code：当前跳转 HuggingFace，不稳定
- 量子位：当前 403
