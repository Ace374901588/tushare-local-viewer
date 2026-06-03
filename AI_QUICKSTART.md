# AI Quickstart

这份文件给 AI 助手快速读取。目标是让下载本仓库后可以本地开箱使用，同时不越过项目边界。

## 一句话定位

TuShare Local Viewer 是只读的本地 TuShare MySQL 数据库浏览/覆盖检查器。它不是下载器、不是 ingestion app、不是交易系统、不是分析系统。

## 首次使用

前置要求：Python 3.11+。

```powershell
cd D:\CodexProject\tushare-local-viewer
python -m pip install -e .[dev]
python -m tushare_viewer check-config
python -m tushare_viewer serve --host 127.0.0.1 --port 8770
```

浏览器打开：

```text
http://127.0.0.1:8770/
```

只绑定 `127.0.0.1`。不要暴露公网。

## 配置文件

读取顺序：

1. 环境变量。
2. 本地 `.env`。
3. 本地 `.env.example`。

公开仓库只提交 `.env.template`。`.env` 和 `.env.example` 都是本机 ignored 文件。

可用变量：

```dotenv
TUSHARE_MYSQL_HOST=127.0.0.1
TUSHARE_MYSQL_PORT=3306
TUSHARE_MYSQL_USER=
TUSHARE_MYSQL_PWD=
TUSHARE_MYSQL_DATABASE=tushare_data
TUSHARE_VIEWER_REGISTRY=registry/sample
TUSHARE_TRADE_CAL_EXCHANGE=SSE
```

`.env.example` 可以在本机给 AI 记录真实数据库连接信息，但不能提交，不能打印，不能出现在回复、日志、截图或 PR 中。不要在本项目保存 TuShare token。

## AI 禁止事项

- 不打印或提交 MySQL 密码、TuShare token、API key。
- 不新增 TuShare 下载、写库、调度、交易、策略或分析功能。
- 不把 TuShare MCP 加为 runtime dependency。
- 不绕过项目 API 直接查询 MySQL 来做预览。
- 不添加任意 SQL API 或 UI。
- 不提交 `.env`、`.env.example`、本地缓存、私有 registry。

## 数据预览

预览只能走项目 API：

```text
GET /api/overview
GET /api/detail?api=<api_name>
GET /api/preview?api=<api_name>&page=1&page_size=50
```

`/api/preview` 只允许 registry 中登记的接口和过滤字段。不要构造任意 SQL。

## TuShare MCP

本项目不需要 TuShare MCP，不读取、不保存 `TUSHARE_TOKEN`。

如果需要下载数据，使用者应在外部 AI 工具或原始 TuShare registry/data 项目中配置 TuShare MCP 或 TuShare SDK。外部项目完成下载和落库后，本 viewer 只读 MySQL。

## Registry 样本刷新

从原 TuShare registry 项目审计：

```powershell
python -m tushare_viewer registry audit --from D:\CodexProject\TuShare
```

导出：

```powershell
python -m tushare_viewer registry export --from D:\CodexProject\TuShare --profile sample --output D:\CodexProject\tushare-local-viewer-registry-export
```

`export` 会拒绝 secret-like 内容、`.env`、`.env.example`、private/cache/runtime、symlink、非迁移 SQL、非空输出目录。

为避免覆盖当前 `registry/sample`，默认先导出到临时空目录。人工检查后再替换 `registry/sample`。

## 验证

```powershell
python -m pytest -v
git status --short
```

`git status --short` 应只显示本任务相关的文档和公开模板变更。`.env.example` 不应出现。
