# AGENTS.md

## 项目定位

本仓库是 TuShare Local Viewer：只读本地 TuShare MySQL 数据库浏览/覆盖检查器。

它不是 TuShare 下载器，不是 ingestion app，不是交易系统，不是投研分析系统。不要在本仓库中加入下载、落库、调度、交易、策略、AI 分析流水线或任意 SQL 执行能力，除非用户明确提出新的任务并修改项目边界。

## 允许修改范围

- 项目文档、README、AI quickstart、AGENTS 指引。
- `.env.template` 公开空模板。
- 被 `.gitignore` 忽略的本地 `.env.example` 或 `.env`，仅用于本机配置。
- viewer 源码、测试、registry 样本仅在用户明确要求对应代码或样本任务时修改。

不要回退其他人的改动。提交前检查 `git status --short`，只提交本任务相关文件。

## 配置与秘密

配置读取顺序是：

1. 进程环境变量。
2. 本地 `.env`。
3. 本地 `.env.example`。

支持变量：

- `TUSHARE_MYSQL_HOST`
- `TUSHARE_MYSQL_PORT`
- `TUSHARE_MYSQL_USER`
- `TUSHARE_MYSQL_PWD`
- `TUSHARE_MYSQL_DATABASE`
- `TUSHARE_VIEWER_REGISTRY`
- `TUSHARE_TRADE_CAL_EXCHANGE`

规则：

- 永远不要打印、提交、日志记录或最终回复真实 MySQL 密码、TuShare token、API key。
- `.env.template` 是公开模板，必须保持无秘密。
- `.env` 和 `.env.example` 是 ignored 的机器本地文件，不能提交。
- 本项目不需要 `TUSHARE_TOKEN`，不要把 TuShare token 写入本仓库。

## TuShare MCP 边界

本 viewer 不安装、不依赖、不运行 TuShare MCP。TuShare MCP 只应由使用者在外部 AI 工具或原始数据项目中用于下载和落库。

如果需要数据下载，下载、规范化和写入 MySQL 必须发生在本项目之外。完成后，本项目只读 MySQL。

## AI 操作规则

- 不新增下载器、写库逻辑、scheduler、CLI ingestion、交易或分析模块。
- 不新增 MCP runtime dependency。
- 不添加任意 SQL 输入框或可执行任意 SQL 的 API。
- 数据预览只能走本项目 API，例如 `/api/preview`，不要绕过 API 直接查库做预览。
- 如果修改代码或 registry 样本，运行 `python -m pytest -v`。
- 更新代码后可以手动触发 registry 样本刷新，但必须先 audit 并使用空的导出目录。

## 常用命令

前置要求：Python 3.11+。

安装：

```powershell
python -m pip install -e .[dev]
```

检查配置：

```powershell
python -m tushare_viewer check-config
```

启动本地服务：

```powershell
python -m tushare_viewer serve --host 127.0.0.1 --port 8770
```

测试：

```powershell
python -m pytest -v
```

Registry audit：

```powershell
python -m tushare_viewer registry audit --from D:\CodexProject\TuShare
```

Registry export：

```powershell
python -m tushare_viewer registry export --from D:\CodexProject\TuShare --profile sample --output D:\CodexProject\tushare-local-viewer-registry-export
```

`export` 会拒绝 secret-like 内容、`.env`、`.env.example`、private/cache/runtime、symlink、非迁移 SQL、非空输出目录。

为避免覆盖当前 `registry/sample`，默认导出到临时空目录。人工检查后再替换 `registry/sample`。

## 安全边界

- 服务默认绑定 `127.0.0.1`。
- 不要绑定公网地址，不要把服务暴露到互联网。
- 不要提交 `.env`、`.env.example`、本地缓存、私有 registry 或任何真实秘密。
- 错误信息和文档示例必须避免泄露密码、token、host 中的敏感业务信息。
