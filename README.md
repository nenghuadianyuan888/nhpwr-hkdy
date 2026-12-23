# hkdy.nhpwr.com — 济南能华机电设备有限公司

静态站点（GitHub Pages），由 jinfeipower.com 整站迁移，含中文根目录与 `/EN` 英文镜像。
主机：GitHub（仓库 `nenghuadianyuan888/nhpwr-hkdy`，分支 `main`）；域名解析在西部数码。

## 栏目结构
- `/products/` 产品中心（分类 + 详情）
- `/news/` 新闻资讯 / 产品知识 / 企业风采
- `/about/` 公司介绍 · `/contact/` 联系我们 · `/faq/` 常见问题
- `/EN/` 英文镜像（同构路由）

## SEO / GEO 数据文件（根目录）
- `sitemap.xml`（全量）、`sitemap-zh.xml`、`sitemap-en.xml`
- `llms.txt`（AI 爬虫/大模型索引）、`rss.xml`、`robots.txt`
- IndexNow key 文件 `ba6036a3f7f843879bb61e0f9a3cee48.txt`
- `scripts/indexnow.py` IndexNow 主动推送；`scripts/baidu_push.py` 百度主动推送（需 `BAIDU_TOKEN`）

## 无人化更新（GitHub Actions）
- `.github/workflows/deploy.yml`：push 到 main 后构建并部署到 Pages。
- `.github/workflows/daily-publish.yml`：每日 09:10（北京时间）运行 `gen/generator_daily.py`，
  生成 10 篇资讯 → 重建站点 → 提交推送 main → 触发部署 → IndexNow 推送新增 URL。
- 生成内容追加到 `data/generated_news.jsonl`；当日已达 10 篇则跳过，不重复生成。

## 公司信息
名称：济南能华机电设备有限公司
地址：济南市高新区联合财富广场1号楼1506
电话：0531-68684888 · 微信/手机：18766446695 · WhatsApp：+8618766446695
邮箱：18766446695@163.com

## 一次性手动配置（需登录，详见交接清单）
1. GitHub 仓库 Settings → Pages → Source = GitHub Actions。
2. 西部数码 DNS：`hkdy` CNAME → `nenghuadianyuan888.github.io`。
3. 各搜索/AI 站长平台验证站点并提交 sitemap；百度 token 存入仓库 Secret `BAIDU_TOKEN`。
