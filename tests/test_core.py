import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import pytest


def test_config_normalizes_adapter_and_reloads(monkeypatch):
    from config import ConfigManager
    monkeypatch.setenv("MODEL_CONFIG", json.dumps({"one": {
        "provider": " OpenAI ", "model_name": "test", "api_key_env": "POLICY_TEST_KEY"
    }}))
    manager = ConfigManager("missing.env")
    assert manager.get_model("one").provider == "openai"
    monkeypatch.setenv("MODEL_CONFIG", json.dumps({"two": {"model_name": "test"}}))
    manager.load_config()
    assert list(manager.models) == ["two"]


def test_example_config_loads_without_placeholder_keys(monkeypatch):
    from config import ConfigManager
    from conftest import ROOT
    for name in ("MODEL_CONFIG", "DEFAULT_MODEL", "OPENAI_API_KEY", "DEEPSEEK_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    manager = ConfigManager(str(ROOT / ".env.example"))
    assert manager.get_default_model().id == "deepseek_chat"
    assert manager.get_default_model().model_name == "deepseek-chat"
    assert manager.get_available_models() == []


@pytest.mark.parametrize("wrapped", [False, True])
def test_mcp_config_accepts_both_layouts(tmp_path, wrapped):
    from main import read_mcp_config
    config = {"files": {"command": "test-command", "args": []},
              "web": {"url": "http://localhost:8000/mcp/"}}
    path = tmp_path / "mcp.json"
    path.write_text(json.dumps({"mcpServers": config} if wrapped else config), encoding="utf-8")
    actual = read_mcp_config(str(path))
    assert actual["files"]["transport"] == "stdio"
    assert actual["web"]["transport"] == "streamable_http"


@pytest.mark.parametrize("content", ["{broken", "[]", '{"mcpServers": []}', '{"x": 1}'])
def test_invalid_mcp_is_not_silently_ignored(tmp_path, content):
    from main import read_mcp_config
    path = tmp_path / "mcp.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError):
        read_mcp_config(str(path))


def test_missing_mcp_does_not_start_client(monkeypatch):
    import main
    def unexpected(*a, **kw):
        raise AssertionError("No client should be created")
    monkeypatch.setattr(main, "MultiServerMCPClient", unexpected)
    assert asyncio.run(main.load_mcp_tools_from_config("missing.json")) == []


def test_model_adapter_honors_endpoint_and_output_cap():
    import config
    from main import get_model
    item = config.config_manager.get_model("test")
    item.model_name = "deepseek-chat"
    item.max_tokens = 128000
    model = get_model("test")
    assert model.model_name == "deepseek-chat"
    assert model.max_tokens == 4000
    assert model.openai_api_base == "http://127.0.0.1:1/v1"


@pytest.mark.parametrize("budget", [0, -1, "4000", True])
def test_invalid_output_budget_rejected(budget):
    import config
    from main import get_model
    config.config_manager.get_model("test").max_tokens = budget
    with pytest.raises(ValueError, match="max_tokens"):
        get_model("test")


def test_anthropic_adapter_imports_without_request():
    import config
    from main import get_model
    item = config.config_manager.get_model("test")
    item.provider = "anthropic"
    item.model_name = "test-anthropic-model"
    assert get_model("test").max_tokens == 4000


def test_empty_input_is_rejected_before_model(monkeypatch):
    import main
    def unexpected(*a, **kw):
        raise AssertionError("Model should not be called")
    monkeypatch.setattr(main, "get_model", unexpected)
    with pytest.raises(ValueError, match="不能为空"):
        asyncio.run(main.run(" \n "))


def test_tool_incompatible_model_rejected(monkeypatch, tmp_path):
    import config
    import main
    config.config_manager.get_model("test").supports_tools = False
    async def tools(*a):
        return [SimpleNamespace(name="test_tool")]
    monkeypatch.setattr(main, "load_mcp_tools_from_config", tools)
    with pytest.raises(ValueError, match="不支持工具"):
        asyncio.run(main.run("test policy", model_id="test", run_dir=str(tmp_path / "run")))


def test_complete_flow_exports_report_separately(fake_model, tmp_path):
    from main import run
    from pypdf import PdfReader
    logs = []
    result = asyncio.run(run("公开政策测试文本", model_id="test", run_dir=str(tmp_path / "run"),
                             log_callback=logs.append))
    assert result["warnings"] == []
    assert all(marker in result["report_md"] for marker in
               ["TEST_INTENT", "TEST_GAPS", "TEST_POSITIVE", "TEST_RISKS"])
    assert Path(result["markdown_path"]).read_text(encoding="utf-8") == result["report_md"]
    record = json.loads(Path(result["json_path"]).read_text(encoding="utf-8"))
    assert record["status"] == "completed"
    assert record["user_query"] == "公开政策测试文本"
    assert len(record["input_sha256"]) == 64
    assert record["tool_call_trace"] == "not_collected"
    assert len(record["agents"]) == 4
    assert all(agent["status"] == "completed" for agent in record["agents"])
    assert any("三向并发" in line for line in logs)
    reader = PdfReader(result["pdf_path"])
    assert reader.pages[0].extract_text().strip()
    pdf_text = "\n".join(page.extract_text() for page in reader.pages)
    assert "TEST_INTENT" in pdf_text
    assert "政策" in pdf_text
    assert record["session_id"] not in pdf_text


def test_pdf_failure_preserves_markdown(fake_model, tmp_path, monkeypatch):
    from main import run
    from 参考.md2pdf import MarkdownToPDFConverter
    def fail(*a, **kw):
        raise RuntimeError("test export failure")
    monkeypatch.setattr(MarkdownToPDFConverter, "convert_markdown_to_pdf", fail)
    result = asyncio.run(run("test policy", model_id="test", run_dir=str(tmp_path / "run")))
    assert Path(result["markdown_path"]).is_file()
    assert result["pdf_path"] is None
    assert "test export failure" in result["warnings"][0]


def test_failure_record_is_terminal(tmp_path, monkeypatch):
    import main
    class BrokenModel:
        async def ainvoke(self, messages):
            raise RuntimeError("test model failure")
    monkeypatch.setattr(main, "get_model", lambda *a, **kw: BrokenModel())
    monkeypatch.setattr(main, "build_agents", lambda *a: {})
    with pytest.raises(RuntimeError, match="test model failure"):
        asyncio.run(main.run("test policy", model_id="test", run_dir=str(tmp_path / "run")))
    record_path = next((tmp_path / "run").glob("session_*.json"))
    record = json.loads(record_path.read_text(encoding="utf-8"))
    assert record["status"] == "failed"
    assert record["errors"][0]["type"] == "RuntimeError"
    assert not any(a["status"] == "running" for a in record["agents"])
    assert not (tmp_path / "run" / "report.md").exists()


def test_three_analysis_branches_really_overlap(monkeypatch):
    import main
    async def scenario():
        started = []
        ready = asyncio.Event()
        class IntentModel:
            async def ainvoke(self, messages):
                return SimpleNamespace(content="intent")
        class Agent:
            def __init__(self, name):
                self.name = name
            async def ainvoke(self, messages):
                started.append(self.name)
                if len(started) == 3:
                    ready.set()
                await asyncio.wait_for(ready.wait(), timeout=2)
                return {"messages": [SimpleNamespace(content=self.name)]}
        monkeypatch.setattr(main, "build_agents", lambda *a: {
            name: {"agent": Agent(name), "system": "test"}
            for name in ("gaps", "positive", "negative")
        })
        result = await main.build_workflow(IntentModel(), []).ainvoke({"policy_text": "test"})
        assert set(started) == {"gaps", "positive", "negative"}
        assert "report_md" in result
    asyncio.run(scenario())


def test_cli_writes_report_text_not_result_dict(tmp_path, monkeypatch):
    import main
    async def fake_run(*a, **kw):
        return {"report_md": "# report\ncontent", "json_path": "test.json"}
    monkeypatch.setattr(main, "run", fake_run)
    output = tmp_path / "nested" / "report.md"
    assert main.main(["--policy_text", "test", "--output", str(output), "--no-pdf"]) == 0
    assert output.read_text(encoding="utf-8") == "# report\ncontent"


def test_cli_failure_returns_nonzero(monkeypatch):
    import main
    async def fail(*a, **kw):
        raise RuntimeError("test failure")
    monkeypatch.setattr(main, "run", fail)
    assert main.main(["--policy_text", "test"]) == 1


def test_branch_failure_cancels_other_branches(tmp_path, monkeypatch):
    import main
    async def scenario():
        started = []
        cancelled = []
        ready = asyncio.Event()
        class IntentModel:
            async def ainvoke(self, messages):
                return SimpleNamespace(content="intent")
        class Agent:
            def __init__(self, name):
                self.name = name
            async def ainvoke(self, messages):
                started.append(self.name)
                if len(started) == 3:
                    ready.set()
                await ready.wait()
                if self.name == "gaps":
                    raise RuntimeError("branch failed")
                try:
                    await asyncio.Event().wait()
                except asyncio.CancelledError:
                    cancelled.append(self.name)
                    raise
        monkeypatch.setattr(main, "get_model", lambda *a, **kw: IntentModel())
        monkeypatch.setattr(main, "build_agents", lambda *a: {
            name: {"agent": Agent(name), "system": "test"}
            for name in ("gaps", "positive", "negative")
        })
        with pytest.raises(RuntimeError, match="branch failed"):
            await asyncio.wait_for(main.run("test", run_dir=str(tmp_path / "run")), timeout=5)
        assert set(cancelled) == {"positive", "negative"}
        record = json.loads(next((tmp_path / "run").glob("session_*.json")).read_text(encoding="utf-8"))
        assert record["status"] == "failed"
        assert not any(a["status"] == "running" for a in record["agents"])
    asyncio.run(scenario())


def test_pdf_has_chinese_fallback_without_system_fonts(tmp_path, monkeypatch):
    from pypdf import PdfReader
    from reportlab.pdfbase import pdfmetrics
    from 参考.md2pdf import MarkdownToPDFConverter
    for name in ("ChineseFont", "ChineseFont-Bold"):
        monkeypatch.delitem(pdfmetrics._fonts, name, raising=False)
    with monkeypatch.context() as patch:
        patch.setattr("os.path.exists", lambda path: False)
        converter = MarkdownToPDFConverter(output_dir=str(tmp_path))
    source = tmp_path / "source.md"
    source.write_text("# 政策测试\n\n**中文内容**\n\nOFFLINE_TEST", encoding="utf-8")
    output = converter.convert_markdown_to_pdf(str(source))
    text = "".join(page.extract_text() for page in PdfReader(output).pages)
    assert "政策测试" in text
    assert "中文内容" in text
