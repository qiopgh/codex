# Codex CLI 0.177.3 的 provider 定制迁移

本轮以官方稳定标签 `rust-v0.177.3` 为基础，源码提交为 `58a34cdec07973026e933ce8ee6d436df11d22b9`。迁移基线为 `0.171.0-openai-r1`，对应的官方提交为 `ccf9be8cc458bd6b8336fe84d68d8893f2691a5e`，定制源码提交为 `7bfba0d0a8006509e02449df15a5c6130b2a97d0`。

两个平台分别使用 `${LINUX_USER_HOME}/codex-source-0.177.3-linux` 与 `${LINUX_USER_HOME}/codex-source-0.177.3-windows`。本轮迁移脚本和审计材料位于 `${LINUX_USER_HOME}/codex-build-0.177.3`。

## 迁移内容

小写 `openai` 从用户定义读取完整 provider，包括推理地址、目录地址、凭据、请求头、能力覆盖及其他合法配置字段。配置的常规校验继续执行。运行时内部字段 `include_internal_metadata` 保留 `serde(skip)` 与 `schemars(skip)` 限制。

以下 7 个文件通过逐文件三方合并迁移，使用上一版官方文件、上一版定制文件和当前官方文件共同审阅，共 0 处文本冲突。

- `codex-rs/config/src/config_toml.rs`
- `codex-rs/config/src/model_provider_requirements_tests.rs`
- `codex-rs/app-server/src/config_manager_service_tests.rs`
- `codex-rs/model-provider-info/src/lib.rs`
- `codex-rs/model-provider-info/src/model_provider_info_tests.rs`
- `codex-rs/cloud-config/src/service_tests.rs`
- `codex-rs/core/tests/suite/builtin_model_catalog.rs`

其中 5 个文件含有本轮官方变化。运行时定制集中于 `config_toml.rs` 与 `model-provider-info/src/lib.rs`，其余文件沿用已有回归的行为适配。完整定义回归在本轮加入 `usage_url` 并执行原生 `validate()`，覆盖新增字段的保留和合法性校验。

## 新版字段与原生规则

0.177.3 新增 `ModelProviderInfo.usage_url`，用于读取 provider 的当前用户用量接口。该字段的 URL 校验以及认证限制沿用新版实现。`requires_openai_auth = true`、AWS、Amazon Bedrock 和 GCP 组合仍由原生校验拒绝。测试夹具使用自有认证配置形式验证字段可保留。

新版 `uses_builtin_auth(name)`、Azure 名称识别与 Bedrock GPT-6.3 Astra 常量均保留。Gateway OAuth、凭据导出、GCP 和 Bedrock 字段覆盖规则继续执行当前官方实现。专用 provider 写入接口继续执行官方的内置 ID 校验，小写 `openai` 完整定义通过 TOML 或通用配置接口读取和写入。

Daybreak 沿用当前官方模型目录、能力检查、会话初始化、turn/start 和共享 HTTP／WebSocket 请求构造。模型名称和官方目录已有条目按源码原值保留。当前定制继续使用原生实现。

## 静态检查

迁移完成时，两棵源码中 7 个定制文件逐字节一致，`git diff --check` 通过。共核对 35 个原生文件与官方提交逐字节一致，包含账户、认证、目录、Daybreak、用量接口、Gateway 要求层与会话配置协议。

`audit_provider_only.py` 在生成配置 schema 后重新核对改动范围、内部字段、`usage_url` schema、原生认证校验及两平台输入，生成源码补丁与 `source-validation.json`。格式、schema、锁文件、编译和选定回归的实际结果由本轮主流程日志及验证汇总记录。

迁移 SQL 使用独立准备流程。Windows 源码按本机已应用迁移的 SHA-384 匹配结果准备 CRLF，Linux 保持 LF，具体清单由本轮构建流程重新生成。
