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
`gen/generator_daily.py` 每日生成 10 篇资讯并重建站点、提交推送；
由 GitHub Actions `daily-publish.yml` 每日 09:10（北京时间）调度，生成内容追加到
`data/generated_news.jsonl`；推送 main 后 `deploy.yml` 自动重新部署 Pages。
新增 URL 自动走 IndexNow 即时推送；百度主动推送读 Secret `BAIDU_TOKEN`（每日额度封顶 8 条）。

## 搜索/AI 索引接入状态
- Google Search Console：根域名 nhpwr.com 已验证，sitemap 已提交
- Bing Webmaster：HTML meta 验证成功，sitemap 已提交
- IndexNow：key 文件在线，全量 + 新增即时推送
- 百度站长：站点验证成功，API 主动推送已通；sitemap 后台待额度放开后提交
- 头条搜索站长 / 搜狗站长 / 神马：待登录后验证并提交 sitemap

## 联系
电话 0531-68684888 · 微信/手机 18766446695 · WhatsApp +8618766446695 · 18766446695@163.com
