import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from conftest import ROOT


def test_cli_with_local_openai_protocol_server(tmp_path):
    requests = []
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append(payload)
            body = json.dumps({
                "id": "local-test", "object": "chat.completion", "created": 0,
                "model": payload["model"],
                "choices": [{"index": 0, "finish_reason": "stop", "message": {
                    "role": "assistant", "content": "OFFLINE_PROTOCOL_TEST_RESULT"
                }}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            }).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    env = dict(os.environ)
    env["POLICY_TEST_URL"] = f"http://127.0.0.1:{server.server_port}/v1"
    env["PYTHONUTF8"] = "1"
    env["NO_PROXY"] = "127.0.0.1,localhost"
    try:
        result = subprocess.run(
            [sys.executable, str(ROOT / "main.py"), "--policy_text", "OFFLINE_INPUT_SENTINEL",
             "--model", "test", "--run-dir", str(tmp_path / "run"),
             "--output", str(tmp_path / "cli.md"), "--no-pdf"],
            cwd=tmp_path, env=env, capture_output=True, text=True, encoding="utf-8", timeout=90,
        )
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=5)
    assert result.returncode == 0, result.stdout + result.stderr
    assert len(requests) == 4
    assert all(p["model"] == "test-model" for p in requests)
    assert all("OFFLINE_INPUT_SENTINEL" in json.dumps(p) for p in requests)
    report = (tmp_path / "cli.md").read_text(encoding="utf-8")
    assert report.count("OFFLINE_PROTOCOL_TEST_RESULT") == 4
    assert len(list((tmp_path / "run").glob("session_*.json"))) == 1


def test_streamlit_without_key_cannot_start(monkeypatch):
    import config
    from streamlit.testing.v1 import AppTest
    config.config_manager.get_model("test").api_key = None
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not app.exception
    app.text_area[0].set_value("公开政策测试文本").run()
    analyze = next(button for button in app.button if "开始分析" in button.label)
    assert analyze.disabled


def test_streamlit_analysis_uses_backend_logs(fake_model):
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=45).run()
    app.text_area[0].set_value("公开政策测试文本").run()
    next(button for button in app.button if "开始分析" in button.label).click().run()
    assert not app.exception
    assert "TEST_INTENT" in app.session_state["current_report"]
    assert len(app.session_state["analysis_history"]) == 1
    assert any("[stage]" in line for line in app.session_state["log_messages"])
    assert not app.get("progress")
