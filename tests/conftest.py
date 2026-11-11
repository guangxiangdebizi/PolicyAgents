import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def isolated_config(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    monkeypatch.setenv("LANGCHAIN_TRACING_V2", "false")
    monkeypatch.setenv("POLICY_TEST_KEY", "test-only-not-a-secret")
    monkeypatch.setenv("POLICY_TEST_URL", "http://127.0.0.1:1/v1")
    monkeypatch.setenv("DEFAULT_MODEL", "test")
    monkeypatch.setenv("MODEL_CONFIG", json.dumps({"test": {
        "display_name": "Offline test model", "provider": "openai",
        "model_name": "test-model", "api_key_env": "POLICY_TEST_KEY",
        "base_url_env": "POLICY_TEST_URL", "max_tokens": 4000,
        "supports_tools": True,
    }}))
    import config
    monkeypatch.setattr(config, "config_manager", config.ConfigManager("missing.env"))


@pytest.fixture
def fake_model(monkeypatch):
    from langchain_core.language_models.fake_chat_models import FakeListChatModel
    import main
    model = FakeListChatModel(responses=["TEST_INTENT", "TEST_GAPS", "TEST_POSITIVE", "TEST_RISKS"])
    monkeypatch.setattr(main, "get_model", lambda *a, **kw: model)
    return model
