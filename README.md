# hkdy.nhpwr.com — 济南能华机电设备有限公司

静态站点（GitHub Pages），由 jinfeipower.com 整站迁移，含中文根目录与 `/EN` 英文站。

## 目录结构
- `/products/` 产品中心（分类 + 详情）
- `/news/` 新闻资讯 / 产品知识 / 企业风采
- `/about/` 公司介绍 · `/contact/` 联系我们 · `/faq/` 常见问题
- `/EN/` 英文镜像
- `sitemap.xml` `sitemap-zh.xml` `sitemap-en.xml` `llms.txt` `rss.xml`
- `scripts/indexnow.py` IndexNow 推送；`scripts/baidu_push.py` 百度主动推送

## 无人化更新
`.github/workflows/daily-publish.yml` 每天 09:10（北京时间）运行 `gen/generator_daily.py`，
生成 10 篇资讯并重建站点、提交推送，随后向 IndexNow / 百度主动推送新增链接；内容追加到 `data/generated_news.jsonl`。

### AI 写作后端（OpenAI 兼容）
生成器优先调用配置的 LLM 接口；未配置或调用失败时自动回退本地长文模板，定时任务不中断。
在仓库 **Settings → Secrets and variables → Actions** 配置：
- `LLM_BASE_URL`：兼容端点，如 `https://ark.cn-beijing.volces.com/api/v3`
- `LLM_MODEL`：模型名（如 `doubao-pro-32k`、`deepseek-chat`、`gpt-4o-mini`）
- `LLM_API_KEY`：接口密钥
- `LLM_MAX_TOKENS`：可选，默认 1600

AI 输出会被清洗：剥离脚本/外链，替换旧品牌与旧联系方式，禁止在正文出现电话、微信、邮箱、地址；联系方式统一由页面模板追加。

## 联系
电话 0531-68684888 · 微信/手机 18766446695 · WhatsApp +8618766446695 · 18766446695@163.com
