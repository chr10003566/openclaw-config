# News Sources

## Scope

news agent 只负责新闻、产品动态、市场机会和 AI 行业动态。

不负责论文推荐、arXiv、HuggingFace Papers、论文 Research Discovery。
这些内容交给 ai-knowledge agent。

## Source Strategy

Morning Brief 使用固定源直连 / RSS / API 优先，SearXNG 只作为备用搜索兜底。

## Primary Sources

### 1. 36Kr RSS

- URL: https://www.36kr.com/feed
- Type: RSS
- Purpose:
  - 中文 AI 产品动态
  - 创业公司
  - 商业化机会
  - 融资与市场趋势
- Status: available

### 2. TechCrunch AI RSS

- URL: https://techcrunch.com/category/artificial-intelligence/feed/
- Type: RSS
- Purpose:
  - 海外 AI 产品动态
  - Startup
  - AI 公司与融资
  - 产品发布
- Status: available

## Secondary Sources

### 3. 机器之心

- URL: https://www.jiqizhixin.com
- Type: direct webpage
- Purpose:
  - 中文 AI 技术资讯
  - 模型、算法、产业动态
- Status: direct page available, RSS not confirmed

### 4. The Verge

- URL: https://www.theverge.com
- Type: direct webpage
- Purpose:
  - 海外科技产品趋势
  - 消费级 AI 产品
  - 大厂产品动态
- Status: direct page available, AI category path not confirmed

## Backup Search

### SearXNG

- URL: http://127.0.0.1:8888
- Type: fallback search
- Purpose:
  - 当固定源不足时，补充搜索
- Status:
  - OpenClaw 已连接
  - Bing / Bing News 可能返回空
  - 不作为主信息源

## Excluded From news Agent

以下来源不在 news-morning-brief 中处理：

- arXiv
- HuggingFace Papers
- Papers with Code
- 论文推荐
- 论文精读
- HF Papers Research Discovery

这些交给 ai-knowledge agent。

## Morning Brief Sections

1. 今日重点
2. AI / 产品 / 市场动态
3. 创业与商业化机会
4. 值得继续跟进
5. 今日建议

## Rules

- 不编造新闻。
- 固定源拿不到内容时，明确说明。
- 不把论文动态混入 news agent。
- 不把 habit tracker、个人复盘混入 news agent。
- 输出要短、清晰、有行动建议。
