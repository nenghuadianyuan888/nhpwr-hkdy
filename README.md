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
由云主机 cron 调度，生成内容追加到 `data/generated_news.jsonl`。

## 联系
电话 0531-68684888 · 微信/手机 18766446695 · WhatsApp +8618766446695 · 18766446695@163.com
