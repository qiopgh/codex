"""逐文件迁移上一版 provider 定制，并核对新版原生能力与认证边界。"""

import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


ROOT = Path("/home/debian/codex-build-0.177.3")
OLD = Path("/home/debian/codex-source-0.171.0-linux")
BASE = "ccf9be8cc458bd6b8336fe84d68d8893f2691a5e"
CUSTOM = "7bfba0d0a8006509e02449df15a5c6130b2a97d0"
NEW = "58a34cdec07973026e933ce8ee6d436df11d22b9"
LINUX = Path("/home/debian/codex-source-0.177.3-linux")
WINDOWS = Path("/home/debian/codex-source-0.177.3-windows")
names = (
    "codex-rs/config/src/config_toml.rs",
    "codex-rs/config/src/model_provider_requirements_tests.rs",
    "codex-rs/app-server/src/config_manager_service_tests.rs",
    "codex-rs/model-provider-info/src/lib.rs",
    "codex-rs/model-provider-info/src/model_provider_info_tests.rs",
    "codex-rs/cloud-config/src/service_tests.rs",
    "codex-rs/core/tests/suite/builtin_model_catalog.rs",
)

records = []
contents = {}
for source in (LINUX, WINDOWS):
    assert subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source, text=True).strip() == NEW
    assert not subprocess.check_output(["git", "status", "--porcelain"], cwd=source)
for name in names:
    ancestor = subprocess.check_output(["git", "show", BASE + ":" + name], cwd=OLD)
    custom = subprocess.check_output(["git", "show", CUSTOM + ":" + name], cwd=OLD)
    upstream = (LINUX / name).read_bytes()
    with tempfile.TemporaryDirectory(prefix="codex-provider-port-") as temporary:
        paths = [Path(temporary) / kind for kind in ("custom", "base", "upstream")]
        for path, data in zip(paths, (custom, ancestor, upstream)):
            path.write_bytes(data)
        result = subprocess.run(["git", "merge-file", "-p", *map(str, paths)], capture_output=True)
    assert result.returncode == 0, "三方合并发生未审阅冲突：" + name
    text = result.stdout.decode()
    assert not any(marker in text for marker in ("<<<<<<<", "=======", ">>>>>>>", "experimental_daybreak_app_compat"))
    contents[name] = text.encode()
    records.append({"path": name, "upstream_changed": ancestor != upstream, "three_way_merge": "clean",
                    "semantic_adaptations": [], "sha256": hashlib.sha256(contents[name]).hexdigest()})

# 复用完整定义回归，同时覆盖本版新增字段在合并后的保留情况。
name = "codex-rs/model-provider-info/src/model_provider_info_tests.rs"
text = contents[name].decode()
before = 'requires_openai_auth = false\\n{}",'
after = r'requires_openai_auth = false\nusage_url = \"https://proxy.example/v1/usage/me\"\n{}",'
assert text.count(before) == 1
text = text.replace(before, after, 1)
before = '            let builtins = built_in_model_providers(inference_url.map(str::to_owned));'
assert text.count(before) == 1
text = text.replace(before, '            configured.validate().unwrap();\n' + before, 1)
contents[name] = text.encode()
entry = next(row for row in records if row["path"] == name)
entry["semantic_adaptations"] = ["沿用完整定义回归，加入 usage_url 并调用原生校验，验证新增字段可保留。"]
entry["sha256"] = hashlib.sha256(contents[name]).hexdigest()

lib = contents["codex-rs/model-provider-info/src/lib.rs"].decode()
official_lib = (LINUX / "codex-rs/model-provider-info/src/lib.rs").read_text()
assert lib.count("if key == OPENAI_PROVIDER_ID {") == 1
assert "model_providers.insert(key, provider);" in lib
assert '#[serde(skip)]\n    #[schemars(skip)]\n    pub include_internal_metadata: bool' in lib
for start, end in (
    ("    pub fn supports_cyber_access_programs(", "    pub fn is_openai("),
    ("    pub fn validate_gcp_credential_file(", "    pub fn validate("),
    ("    pub fn validate(&self) -> std::result::Result", "    /// Resolve configured request headers"),
    ("        } else if matches!(\n            key.as_str(),\n            AMAZON_BEDROCK_PROVIDER_ID", "pub fn create_oss_provider("),
    ("pub fn merge_gcp_provider_overrides(", "pub fn create_oss_provider("),
    ("pub fn uses_builtin_auth(", "/// Built-in default provider list."),
):
    actual = lib[lib.index(start):lib.index(end, lib.index(start))]
    expected = official_lib[official_lib.index(start):official_lib.index(end, official_lib.index(start))]
    assert actual == expected, start
config = contents["codex-rs/config/src/config_toml.rs"].decode()
assert 'if key.as_str() == "openai"' not in config
assert '&& provider.name.trim().is_empty()' in config
assert "provider\n                .validate_gcp_credential_file()" in config
assert "/// 目录请求使用该 provider 的凭据，只应配置用户信任的端点。" in lib
assert 'pub usage_url: Option<RedactedString>' in lib
assert 'pub use codex_client::is_azure_provider_name;' in lib
assert 'AMAZON_BEDROCK_GPT_6_3_ASTRA_MODEL_ID' in lib
native = (
    "codex-rs/model-provider-info/src/capabilities.rs",
    "codex-rs/model-provider-info/src/oauth_session.rs",
    "codex-rs/model-provider-info/src/gateway_oauth.rs",
    "codex-rs/model-provider/src/catalog_factory.rs",
    "codex-rs/model-provider/src/models_endpoint.rs",
    "codex-rs/model-provider/src/request_setup.rs",
    "codex-rs/model-provider/src/gateway_auth.rs",
    "codex-rs/model-provider/src/gateway_export.rs",
    "codex-rs/app-server/src/request_processors/account_processor/gateway_oauth.rs",
    "codex-rs/core/src/compact_remote_v2_attempt.rs",
    "codex-rs/core/src/session/step_context.rs",
    "codex-rs/core/src/session/turn.rs",
    "codex-rs/core/src/session/world_state.rs",
    "codex-rs/features/src/lib.rs",
)
for source in (LINUX, WINDOWS):
    for name, content in contents.items():
        (source / name).write_bytes(content)
    subprocess.run(["git", "diff", "--check"], cwd=source, check=True)
    assert set(subprocess.check_output(["git", "diff", "--name-only"], cwd=source, text=True).splitlines()) == set(contents)
    assert all((source / name).read_bytes() == content for name, content in contents.items())
    for name in native:
        official = subprocess.check_output(["git", "show", NEW + ":" + name], cwd=source)
        assert (source / name).read_bytes() == official, name
record = {"version": "0.177.3", "revision": "openai-r1", "previous_custom_commit": CUSTOM,
          "previous_official_commit": BASE, "base_commit": NEW, "sources": [str(LINUX), str(WINDOWS)],
          "files": records, "manual_conflicts_resolved": 0,
          "native_cyber_capability_and_oauth_boundaries_preserved": True,
          "gcp_validation_and_merge_preserved": True, "internal_metadata_not_configurable": True,
          "daybreak_compat_removed_in_previous_revision": True, "only_provider_customization_ported": True,
          "new_usage_url_validation_preserved": True, "builtin_auth_name_classification_preserved": True,
          "upstream_provider_changes": ["usage_url 字段及原生端点和认证限制", "uses_builtin_auth 名称分类", "Azure 名称识别", "Bedrock GPT-6.3 Astra 常量"]}
(ROOT / "source-preparation.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(record, ensure_ascii=False))
