# Codex CLI 0.177.3 自定义 provider openai-r1 修订

基于官方稳定标签 `rust-v0.177.3`，官方提交 `58a34cdec07973026e933ce8ee6d436df11d22b9`。本次于 2026-12-12 从 0.171.0-openai-r1 迁移到执行时确认的最新稳定版 0.177.3，继续只保留 provider 定制。`--version` 仍显示 `codex-cli 0.177.3`，通过包内 `custom-build.json` 的 `patch = "openai-r1"` 和 SHA-256 区分修订。

ChatGPT Learn 官方更新日志已列出 0.177.3。版本由官方更新日志、正式 Release、标签对象与源码提交交叉确认。原始记录见 `official-version-verification.json` 与 `official-latest-recheck.json`。

## 定制范围

只保留小写 `openai` 接受完整自定义 provider 定义。现有地址、密钥、请求头、能力覆盖和其他合法配置字段沿用用户定义。`include_internal_metadata` 继续是不可配置、不可序列化的运行时字段。

Daybreak 的程序选择、能力与授权处理沿用官方原生实现，模型名称按目录原值使用。现有定制采用原生 Daybreak 路径，旧兼容标记和 `experimental_daybreak_app_compat` 已在此前修订中删除。GCP 与 Bedrock 的字段级覆盖约束及 Gateway OAuth 的认证和投递限制沿用新版实现。

原生 `capabilities.cyber_access_programs` 以显式值优先，省略时按 provider ID 判断，小写 `openai` 默认支持 Cyber 程序。程序和模型的真实权限由上游决定。迁移记录包含 7 个文件，其中 5 个文件同时有上游变化，人工解决冲突 0 处。逐文件合并和语义适配见 `source-preparation.json`。

0.177.3 官方内置目录将 GPT-6.3 Astra 设为默认模型，并支持 Amazon Bedrock 和 Google Vertex AI。Bedrock 与 Vertex AI 隐藏平台不支持的 Persistent 推理选项，Vertex AI 同时隐藏 Fast mode。该变化来自同版官方源码和目录，现有配置仍按配置选择模型。

相对 0.171.0，本轮适配新增 `usage_url` 字段，并保留其原生限制。该字段要求 `requires_openai_auth=false`，相关认证与平台校验继续由原生 `validate()` 执行。`uses_builtin_auth(name)`、Azure 名称识别及 Bedrock GPT-6.3 Astra 常量沿用官方实现。完整小写 `openai` 定义通过 TOML 或通用配置写入，专项 provider 接口继续使用原生内置 ID 校验。详情见 `SOURCE-PORT.zh-CN.md`。

从更早版本迁移时，旧配置若存在 `experimental_daybreak_app_compat = true` 或 `false`，应删除该行，其余 provider 配置保留。本轮保留现有配置，并核对旧兼容字段已经不存在。

## 原生 Daybreak 与验证边界

上一修订已删除兼容标记和专用配置项，本轮继续采用官方原生 Daybreak 程序选择及授权实现。历史 App SSH 对照来自 2026-10-22 的 0.163.0，单独保存在 `historical-app-ssh-daybreak-ab.json`，没有当作本轮新版的真实问答验证。本轮推理检查使用本机模拟服务，真实账号权限与 App 重连后的界面需要分别确认。

## 两套完整包

| 平台 | 完整包 | SHA-256 |
| --- | --- | --- |
| windows | `codex-0.177.3-openai-r1-windows-x86_64.zip` | `cd15d2d467a9c97d5c9b74541736488fb3f437083ecc897f39a2ffc09e1e644c` |
| linux | `codex-0.177.3-openai-r1-linux-x86_64.tar.gz` | `5018ff74fe3e8180133dfa18ebcbbffe0b1e73c34a338b734774552892ba9951` |

两平台均为 x86_64／amd64 64 位。包内保留同版本代码宿主、codex-exec-server、rg、包布局元数据及全部官方资源。Windows 还包含命令执行器、沙箱设置及沙箱服务程序，Linux 包含 bwrap。逐文件来源见 `custom-build.json`。

两平台的 `codex-exec-server` 均已实际运行，完成版本、独立协议握手、命令启动、输出和正常退出验证，二进制 SHA-256 与完整包清单匹配。详情见各平台 `*-exec-server-validation.json`。

Linux 主程序使用 GNU 构建，最高 glibc 符号版本要求为 `GLIBC_2.39`，OpenSSL 及其他实际依赖清单见 `binary-inspection.txt`。

## 本机安装结果

Windows App 入口为 `${CODEX_HOME}\bin\codex.exe`，用户级 `CODEX_CLI_PATH` 指向该入口。文件部署状态如下。

- `codex-code-mode-host.new.exe` → `codex-code-mode-host.exe`
- `codex.new.exe` → `codex.exe`

完全退出 App 后完成上述替换，再启动 App。`complete-windows-replacement.ps1` 可核对部署收据并替换，不会关闭进程。

PowerShell 入口为 `${WINDOWS_USER_HOME}\AppData\Local\Programs\OpenAI\Codex\bin\codex.exe`。先由官方原生更新器创建 0.177.3 standalone 槽位，再替换为本轮完整定制包。安装连接与自动更新版本值由正常升级推进到新版。独立 managed daemon 已同步，默认 TUI 启动及 `/status` 已验证，未提交真实推理消息。

Linux 命令入口 `${LINUX_USER_HOME}/.local/bin/codex` 已原子切换到 `${LINUX_USER_HOME}/.codex/overrides/openai-custom-0.177.3-linux-x86_64-r1/bin/codex`。旧包仍可用于回退，现有 App Server 由用户通过 App 原生重启 SSH 连接后加载新修订。

构建、迁移、验证及备份详情分别见 `BUILD.zh-CN.md`、`validation-summary.json`、`WINDOWS-DEPLOYMENT.zh-CN.md` 和 `LINUX-DEPLOYMENT.zh-CN.md`。

与本次完整包对应的 GitHub 修订标签为 `custom-v0.177.3-openai-r1`。
