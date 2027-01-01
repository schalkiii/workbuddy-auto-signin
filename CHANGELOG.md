# Changelog

本项目所有重要变更均记录于此。格式参考 [Keep a Changelog](https://keepachangelog.com/)。

## [Unreleased]

### Added

- 积分到期汇总（吸收自姊妹项目 `ai-ide-daily-checkin` 的客户端口径，纯标准库实现）：`auto` / `silent` 在签到与成长中心全部成功时，通过 `get-user-resource`（带 `User-Agent: CodeBuddyCN`）只读查询活跃权益包，在汇报末尾追加「积分余额 / 最近到期时间与数量 / 7 天内到期」摘要；切片包（`CapacityType=4`）按当日切片余量计、套餐循环包只计余额不计到期，查询失败静默省略不影响主流程与退出码（`summarize_credit_expiry` / `fetch_credit_expiry` / `format_credit_expiry`）。
- 飞书推送增加 curl 回退：`_feishu_notify` 在 `urllib` 请求失败（网络异常或非零业务码）时，额外用系统 `curl`（Windows 带 `--ssl-no-revoke` 规避证书吊销离线检查失败）重发一次相同 payload，成功则不记 `notification_warning`；仍保持单次失败不重试 urlopen、不泄露 Webhook/Secret。新增 `tests/test_credit_expiry.py` 并扩充 `tests/test_feishu.py`。
- 新增 Windows 任务计划一键调度能力（参考 `trae-daily-checkin` 的 `schtasks` 方案）：
  - `install-schedule.bat`：注册名为 `WorkBuddyAutoSignin` 的每日任务（默认 00:05，支持自定义时间）。
  - `scheduled-run.bat`：非交互运行器，供任务计划调用；自动解析 Python 绝对路径、运行 `signin.py auto`、落日志。
  - `uninstall-schedule.bat`：删除任务计划。
  - `run-once.bat`：手动跑一次（测试用）。
  - `scripts/notify.ps1`：把签到结果（JSON 的 `report` 字段）推送到飞书群机器人，通过 `WORKBUDDY_FEISHU_WEBHOOK` 环境变量配置。
- `README.md` 新增「Windows 任务计划」使用方式与项目结构说明。
- 新增本 `CHANGELOG.md`。

### Changed

- 合并上游 `88lin/workbuddy-auto-signin`（至 `c90d5a7`，v1.8.9）：引入上游原生飞书通知与 `.env` 环境文件配置、WorkBuddy 5.13.1+ 迁移后凭据路径优先发现、VSCode CodeBuddy 扩展凭据自动探测、企业版请求头修复（兼容 `exclusive` / `enterprise` 账号类型，且企业版不发送企业身份请求头）、未指定 endpoint 的 CodeBuddy CLI 国际站识别、清单锁文件 PermissionError 退避重试、`bind --force` 防止误合并已绑定账号等。Windows `.bat` 调度脚本全部保留。
- 飞书推送改用上游原生实现：删除 fork 自维护的 `push_feishu` 与旧 `_feishu_notify`，只在上游 `_feishu_notify` 中保留三项 fork 兼容——未设 `WORKBUDDY_FEISHU_WEBHOOK` 环境变量时回退读 `config.json` 的 `feishuWebhook`（环境变量置空即显式禁用）、支持 `--no-push` 参数与 `WORKBUDDY_NO_PUSH` 开关、`config.json` 来源的 webhook 加入脱敏集合。上游原生实现额外支持签名校验与 `.env` 加载，推送失败写入 `notification_warning` 字段而非 print，且多账号只推一条汇总。推送触发范围随之与上游对齐为 `auto` / `silent`（不再单独推 `growth` 和轮询）。
- 测试与 `config.json` 回退的隔离：仅在回退分支对测试进程禁用读取宿主机 `config.json`（上游 `test_feishu.py` 直接单测 `_feishu_notify` 时总是显式设置环境变量，走环境变量分支不受影响）；本地全量 406 个测试通过且未向真实群发送任何请求。
- 新增 `.markdownlint.json` 声明文档风格的规则豁免，理由：MD013（中文表格与徽章 URL 无法压到 80 列）、MD033（README 的居中布局、徽章与 star-history 图片需要内联 HTML）、MD028 / MD036 / MD041 / MD042 / MD060（提示块分段空行、粗体小标题、首行居中 div、无链接徽章、中文全角字符导致表格宽度检测失真）。这些是上游既有的文档风格，逐行改写会与上游每次合并持续冲突；可以真实修复的空行与代码块语言问题已修复。
- 合并上游 `88lin/workbuddy-auto-signin`（至 `ae44b17`，v1.8.8）：引入多账号绑定与自动轮转、WorkBuddy AI 版客户端支持、WorkBuddy 5.12.1 启动器适配、Server酱通知、Windows 一键卸载、Windows CodeBuddy CLI 与 Linux 桌面版凭据探测、签到回执校验与定时签到并发去重等。本 fork 的 `config.json` 外部化、飞书推送与 Windows `.bat` 调度脚本全部保留。
- 飞书推送改挂到上游统一的 `emit()` 出口（原实现分散在 `_dispatch` 各分支，上游重构后已不存在）：多账号模式下只推一条汇总结果，不再每个账号各推一次。
- 服务地址不再支持 `config.json` 的 `endpoint` 字段：上游 AI 版的 endpoint 由凭据 `domain` 决定，全局值会把其中一类请求打到错误后端。`WORKBUDDY_ENDPOINT` 环境变量保留，但仅在凭据未记录 endpoint 时兜底。
- CI：`Tests` workflow 矩阵移除 `macos-latest` 的两个 job。macOS arm64 hosted runner 容量不足时 job 会一直排队，15 分钟后被 GitHub 取消（`The job was not acquired by Runner of type hosted`），使整次 run 误判为失败；macOS 专属用例（`tests/test_qoder_macos*.py`）在非 macOS 上自动跳过，本地仍可完整验证。
- 合并上游 `88lin/workbuddy-auto-signin`（至 `6339d70`）：引入 Qoder CN 每日 Credits 领取（`qoder_signin.py` 及 Windows / macOS 安装脚本）、Qoder macOS 登录态读取、Windows 注册表运行时探测、方括号安装路径与安装自检修复，并新增 `tests/` 测试套件。本 fork 的 `config.json` 外部化、飞书推送与 Windows `.bat` 调度脚本全部保留。

### Fixed

- 修复单元测试会向真实飞书群推送假数据：上游测试大量直接调用 `_run()` / `main()` 且只 mock 业务接口，未 mock 通知通道；开发机存在 `config.json` 时，测试结果会被真实推送。现在 `emit()` 内检测到测试进程（已导入 `unittest`）即跳过推送，`test_serverchan.py` 同时置空 `WORKBUDDY_FEISHU_WEBHOOK`。
- 同步上游成长中心修复：补登日期判断与失败提醒修正；改为先开 Buddy 再派出，避免旅行礼物被覆盖。
- 修复三个调度脚本的 Python 解析：Windows 上 `where python` 常先命中 Microsoft Store 的 `WindowsApps\python.exe` 占位 stub（机器未装 Store 版 Python 时运行时直接失败，退出码 9009，且无窗口下表现为「无输出、看似成功」），导致任务计划每日签到实际从未执行过。现在跳过 `WindowsApps` 路径，依次回退 `python3` 与 `%LOCALAPPDATA%\Programs\Python` 下的真实安装（`run-once.bat` / `scheduled-run.bat` / `install-schedule.bat` 三处统一修复）。
