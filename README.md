# TuShare Local Viewer

TuShare Local Viewer 是一个只读的本地 TuShare MySQL 数据库浏览器和覆盖检查器。它帮助人类用户和 AI 助手查看已经落库的 TuShare 原始表、处理表、字段登记和覆盖状态。

它不是 TuShare 下载器，不是 ingestion app，不负责写库，不是交易系统，也不是投研分析系统。数据下载、清洗、落库和 token 管理应发生在外部项目或使用者自己的 AI 工具链中；本项目只读取本地 MySQL 和本地 registry。

## 功能边界

- 读取本地 MySQL 中已经存在的 TuShare 表。
- 读取 registry 目录中的 `interfaces.yaml`、`processed_interfaces.yaml`、`TABLES.md`、`PROCESSED_TABLES.md` 和 SQL migration 样本。
- 提供本地 Web UI 查看接口列表、表存在性、覆盖配置和受限预览。
- 提供 registry `audit` / `export` 工具，便于从原 TuShare registry 项目手动刷新公开样本。
- 不保存 TuShare token，不调用 TuShare 下载接口，不添加 MCP runtime 依赖，不执行任意 SQL。

## 安装

需要 Python 3.11+。

```powershell
cd D:\CodexProject\tushare-local-viewer
python -m pip install -e .[dev]
```

## 配置

公开仓库只提交 `.env.template`，其中只能放空模板或安全默认值。真实机器可以创建本地 `.env` 或本地 `.env.example`，这两个文件都应被 `.gitignore` 忽略。

配置读取顺序：

1. 当前进程环境变量优先。
2. 本地 `.env`。
3. 本地 `.env.example`。

`.env.example` 在本项目中是 ignored 的机器本地文件，可以给本机 AI 助手记录连接本地 MySQL 所需的敏感配置，但不能上传、提交、贴到日志或最终回复中。公开模板请使用 `.env.template`，并保持密码、token、私有路径为空。

支持的环境变量：

```dotenv
TUSHARE_MYSQL_HOST=127.0.0.1
TUSHARE_MYSQL_PORT=3306
TUSHARE_MYSQL_USER=
TUSHARE_MYSQL_PWD=
TUSHARE_MYSQL_DATABASE=tushare_data
TUSHARE_VIEWER_REGISTRY=registry/sample
TUSHARE_TRADE_CAL_EXCHANGE=SSE
```

说明：

- `TUSHARE_MYSQL_*` 指向本地只读浏览用 MySQL。
- `TUSHARE_VIEWER_REGISTRY` 指向 registry 目录；不设置时默认使用 `registry/sample`。
- `TUSHARE_TRADE_CAL_EXCHANGE` 用于覆盖检查中的交易日历交易所，默认 `SSE`。
- 本项目不需要也不保存 `TUSHARE_TOKEN`。

## 运行

先检查配置：

```powershell
python -m tushare_viewer check-config
```

启动本地服务：

```powershell
python -m tushare_viewer serve --host 127.0.0.1 --port 8770
```

打开：

```text
http://127.0.0.1:8770/
```

安全要求：

- 默认只绑定 `127.0.0.1`。
- 不要绑定 `0.0.0.0`，不要把服务暴露到公网。
- 不要把 `.env`、`.env.example`、本地缓存、私有 registry 或任何真实密码/token 提交到仓库。

## 本地 API

Web UI 和 AI 预览都应走项目 API，而不是绕过本项目直接查询数据库。

- `GET /api/health`
- `GET /api/overview`
- `GET /api/detail?api=<api_name>`
- `GET /api/preview?api=<api_name>&page=1&page_size=50`

预览接口只允许 registry 中登记的接口和允许的过滤字段，`page_size` 会被限制，服务端错误会尽量隐藏 MySQL 密码。

## Registry 样本刷新

如果需要从原 TuShare registry 项目刷新公开样本，请手动 audit/export。示例源项目：

```powershell
python -m tushare_viewer registry audit --from D:\CodexProject\TuShare
```

导出样本：

```powershell
python -m tushare_viewer registry export --from D:\CodexProject\TuShare --profile sample --output D:\CodexProject\tushare-local-viewer-registry-export
```

`export` 会拒绝以下内容：

- secret-like 内容，例如 token、password、api key。
- `.env`、`.env.example`、private/cache/runtime 等私有或运行时目录。
- symlink。
- 非 migration 命名格式的 SQL；SQL 文件名需类似 `001_create_tushare_trade_cal.sql`。
- 非空输出目录；输出目录必须不存在或为空。

为了避免覆盖当前 `registry/sample`，默认先导出到临时空目录。人工检查后再替换 `registry/sample`。

## TuShare MCP

本项目不需要 TuShare MCP，也不保存 TuShare token。

如果使用者需要下载 TuShare 数据，应在自己的 AI 工具中安装并配置 TuShare MCP 或 TuShare SDK。下载、规范化和落库发生在外部或原始数据项目中。完成落库后，本 viewer 通过 MySQL 和 registry 只读查看结果。

## AI 使用规则

AI 助手处理本仓库时必须遵守：

- 不打印、提交、记录 MySQL 密码、TuShare token 或任何私有连接信息。
- 不新增 TuShare 下载、写库、任意 SQL 执行、交易、分析或调度功能。
- 不把 MCP 作为本项目 runtime dependency。
- 预览数据只能走本项目 API，不要绕过 API 直接对 MySQL 做任意查询。
- 代码或 registry 变更后，可以手动运行 registry audit/export 刷新样本，但导出前必须确认目标目录为空或不存在。
- `.env.template` 是公开空模板；`.env` 和 `.env.example` 是本机 ignored 文件。

## 测试

```powershell
python -m pytest -v
```
