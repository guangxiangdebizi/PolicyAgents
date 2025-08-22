import os
import json
import argparse
import asyncio
from typing import TypedDict, Optional, Dict, Any, List, Callable
import json
import uuid
from pathlib import Path
from datetime import datetime
import shutil

from langchain.chat_models import init_chat_model
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import create_react_agent
from langchain_mcp_adapters.client import MultiServerMCPClient

# 导入配置管理
from config import get_model_config, ModelConfig


class PoliceState(TypedDict, total=False):
    policy_text: str
    intent: str
    gaps: str
    positive: str
    negative: str
    report_md: str


async def load_mcp_tools_from_config(config_path: str = "mcp.json") -> List[Any]:
    """Load MCP tools from a JSON config. If file is missing or empty, return [].

    Expected JSON shape (example):
    {
      "filesystem": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-filesystem", "."], "transport": "stdio"},
      "weather": {"url": "http://localhost:8000/mcp/", "transport": "streamable_http"}
    }
    """
    if not os.path.exists(config_path):
        return []
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = json.load(f) or {}
    except Exception:
        return []

    if not isinstance(cfg, dict) or not cfg:
        return []

    client = MultiServerMCPClient(cfg)
    tools = await client.get_tools()
    return tools or []


def _safe_log(cb: Optional[Callable[[str], None]], message: str) -> None:
    try:
        print(message)
        if cb:
            cb(message)
    except Exception:
        # 不影响主流程
        pass


def get_model(model_id: str = None, log_callback: Optional[Callable[[str], None]] = None) -> Any:
    """根据配置获取指定的语言模型"""
    # 如果没有指定模型ID，使用默认模型
    if not model_id:
        from config import get_default_model
        default_model = get_default_model()
        if default_model:
            model_id = default_model.id
        else:
            model_id = "openai_gpt4o_mini"  # 最后的备用选项
    
    # 获取模型配置
    model_config = get_model_config(model_id)
    if not model_config:
        raise ValueError(f"未找到模型配置: {model_id}")
    
    if not model_config.api_key:
        raise ValueError(f"模型 {model_config.display_name} 缺少API密钥 ({model_config.api_key_env})")
    
    _safe_log(log_callback, f"[model] 使用模型: {model_config.display_name} ({model_config.provider}:{model_config.model_name})")

    # 根据提供商创建模型实例
    if model_config.provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=model_config.model_name,
            api_key=model_config.api_key,
            base_url=model_config.base_url,
            temperature=0.1,
            max_tokens=min(model_config.max_tokens, 4000)
        )
    elif model_config.provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            model=model_config.model_name,
            api_key=model_config.api_key,
            base_url=model_config.base_url,
            temperature=0.1,
            max_tokens=min(model_config.max_tokens, 4000)
        )
    else:
        raise ValueError(f"不支持的模型提供商: {model_config.provider}")


def extract_text_from_agent_result(result: Any) -> str:
    """Best-effort extraction of the final assistant text from a create_react_agent result."""
    try:
        messages = result.get("messages")
        if isinstance(messages, list) and messages:
            last = messages[-1]
            # LangChain AIMessage object has .content (could be str or list of content parts)
            content = getattr(last, "content", None)
            if content is None and isinstance(last, dict):
                content = last.get("content")
            if isinstance(content, list):
                # concatenate text parts if structured content
                return "\n".join(
                    [c.get("text", "") if isinstance(c, dict) else str(c) for c in content]
                ).strip()
            if isinstance(content, str):
                return content.strip()
    except Exception:
        pass
    # Fallback
    return str(result)


class JSONRunTracker:
    """简单的JSON运行跟踪器，实时落盘，结构兼容参考转换器。"""

    def __init__(self, dump_dir: str = "src/dump", run_dir: Optional[str] = None):
        self.dump_dir = Path(dump_dir)
        self.dump_dir.mkdir(parents=True, exist_ok=True)
        self.session_id = f"{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}_{uuid.uuid4().hex[:8]}"
        self.json_path = self.dump_dir / f"session_{self.session_id}.json"
        self.run_dir = Path(run_dir) if run_dir else None
        self.data: Dict[str, Any] = {
            "session_id": self.session_id,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "status": "active",
            "user_query": "",
            "active_agents": [],
            "stages": [],
            "agents": [],
            "actions": [],
            "mcp_calls": [],
            "errors": [],
            "warnings": [],
            "final_results": {}
        }
        self._save()

    def _save(self) -> None:
        self.data["updated_at"] = datetime.now().isoformat()
        tmp = self.json_path.with_suffix(self.json_path.suffix + f".{uuid.uuid4().hex}.tmp")
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
            tmp.replace(self.json_path)
        except Exception:
            with open(self.json_path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
            try:
                if tmp.exists():
                    tmp.unlink()
            except Exception:
                pass

    def set_user_query(self, text: str) -> None:
        self.data["user_query"] = text
        self._save()

    def set_active_agents(self, names: List[str]) -> None:
        self.data["active_agents"] = names
        self._save()

    def start_stage(self, name: str, description: str = "") -> None:
        self.data["stages"].append({
            "stage_name": name,
            "description": description,
            "start_time": datetime.now().isoformat()
        })
        self._save()

    def start_agent(self, agent_name: str, action: str = "") -> None:
        self.data["agents"].append({
            "agent_name": agent_name,
            "action": action,
            "start_time": datetime.now().isoformat(),
            "status": "running",
            "result": ""
        })
        self._save()

    def complete_agent(self, agent_name: str, result: str, success: bool = True) -> None:
        for agent in self.data["agents"]:
            if agent.get("agent_name") == agent_name and agent.get("status") == "running":
                agent["status"] = "completed" if success else "failed"
                agent["result"] = result
                agent["end_time"] = datetime.now().isoformat()
                break
        self._save()

    def finalize(self, report_md: str) -> None:
        self.data["final_results"] = {"report_md": report_md}
        self.data["status"] = "completed"
        self._save()


def build_agents(model: Any, tools: List[Any]):
    """Create three specialized ReAct agents for the different analyses."""
    # System prompts guiding each agent's role
    gaps_system = (
        "你是政策解读专家。基于用户提供的最新政策内容，详细分析此新政策弥补了既有政策体系中的哪些空缺、盲点或执行难点，"
        "并说明对应条款/机制如何填补；同时指出与既有政策的衔接关系与潜在冲突，给出证据化、可引用的表述。必要时可检索外部资料。"
    )
    positive_system = (
        "你是政策影响评估专家。基于用户提供的最新政策内容，系统分析此政策在宏观与微观层面的积极影响，"
        "包括但不限于：经济增长、产业结构优化、创新驱动、民生改善、治理效能提升等；给出受益主体与影响机制。"
    )
    negative_system = (
        "你是政策风险与约束评估专家。基于用户提供的最新政策内容，客观识别可能的消极影响与风险，"
        "包括但不限于：执行成本、制度摩擦、区域与群体不均衡、市场扭曲、道德风险、合规与监管压力、外部性等；提出风险缓释建议。"
    )

    gaps_agent = create_react_agent(model, tools)
    positive_agent = create_react_agent(model, tools)
    negative_agent = create_react_agent(model, tools)

    return {
        "gaps": {"agent": gaps_agent, "system": gaps_system},
        "positive": {"agent": positive_agent, "system": positive_system},
        "negative": {"agent": negative_agent, "system": negative_system},
    }


def build_workflow(model: Any, tools: List[Any], tracker: Optional[JSONRunTracker] = None, user_query: str = ""):
    agents = build_agents(model, tools)
    if tracker:
        tracker.set_user_query(user_query)
        tracker.set_active_agents(["intent_analyst", "gaps_analyst", "positive_analyst", "negative_analyst"])

    async def intent_node(state: PoliceState) -> PoliceState:
        policy_text = state.get("policy_text", "").strip()
        if tracker:
            tracker.start_stage("intent", "意图与要点归纳")
            tracker.start_agent("intent_analyst", action="summarize_intent")
        prompt = (
            "你是政策意图分析助手。请对以下最新政策进行意图与要点归纳：\n"
            "1) 政策目标与价值取向\n"
            "2) 关键举措与制度设计\n"
            "3) 目标对象与适用范围\n"
            "4) 与既有政策的关系与边界\n"
            "5) 可能需要重点解读的术语或口径\n\n"
            f"【政策全文】\n{policy_text}"
        )
        resp = await model.ainvoke([
            {"role": "system", "content": "请严格按照要点结构进行专业、凝练的总结。"},
            {"role": "user", "content": prompt},
        ])
        content = getattr(resp, "content", "")
        if isinstance(content, list):
            content = "\n".join([c.get("text", "") if isinstance(c, dict) else str(c) for c in content])
        result_text = str(content).strip()
        if tracker:
            tracker.complete_agent("intent_analyst", result_text, success=True)
        return {"intent": result_text}

    async def run_agent_node(name: str, state_key: str, state: PoliceState) -> PoliceState:
        policy_text = state.get("policy_text", "").strip()
        conf = agents[name]
        agent = conf["agent"]
        system_prompt = conf["system"]
        agent_name_map = {
            "gaps": "gaps_analyst",
            "positive": "positive_analyst",
            "negative": "negative_analyst",
        }
        if tracker:
            tracker.start_agent(agent_name_map.get(name, name), action=f"analyze_{name}")
        messages = [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": (
                    "请结合下述最新政策全文，围绕你的职责进行深度、结构化、可引用的专业分析；"
                    "如需要外部支撑数据或文本，可自行使用可用工具进行检索。\n\n"
                    f"【政策全文】\n{policy_text}"
                ),
            },
        ]
        result = await agent.ainvoke({"messages": messages})
        text = extract_text_from_agent_result(result)
        if tracker:
            tracker.complete_agent(agent_name_map.get(name, name), text, success=True)
        return {state_key: text}

    async def analysis_node(state: PoliceState) -> PoliceState:
        if tracker:
            tracker.start_stage("analysis", "三向并行分析")
        # Run the three analyses concurrently
        gaps_res, pos_res, neg_res = await asyncio.gather(
            run_agent_node("gaps", "gaps", state),
            run_agent_node("positive", "positive", state),
            run_agent_node("negative", "negative", state),
        )
        # Merge results
        merged: PoliceState = {}
        merged.update(gaps_res)
        merged.update(pos_res)
        merged.update(neg_res)
        return merged

    async def report_node(state: PoliceState) -> PoliceState:
        if tracker:
            tracker.start_stage("report", "汇总与排版")
        intent = state.get("intent", "").strip()
        gaps = state.get("gaps", "").strip()
        positive = state.get("positive", "").strip()
        negative = state.get("negative", "").strip()
        md = f"""# 政策深度解读报告\n\n## 1. 意图与要点概述\n\n{intent}\n\n## 2. 填补的政策空缺\n\n{gaps}\n\n## 3. 积极影响评估\n\n{positive}\n\n## 4. 消极影响与风险\n\n{negative}\n"""
        if tracker:
            tracker.finalize(md)
        return {"report_md": md}

    builder = StateGraph(PoliceState)
    builder.add_node("intent", intent_node)
    builder.add_node("analysis", analysis_node)
    builder.add_node("report", report_node)

    builder.add_edge(START, "intent")
    builder.add_edge("intent", "analysis")
    builder.add_edge("analysis", "report")
    builder.add_edge("report", END)

    return builder.compile()


async def run(policy_text: str, model_id: str = None, log_callback: Optional[Callable[[str], None]] = None, run_dir: Optional[str] = None) -> Any:
    _safe_log(log_callback, "[run] 开始执行分析任务")
    tools = await load_mcp_tools_from_config("mcp.json")
    _safe_log(log_callback, f"[mcp] 已加载工具数量: {len(tools)}")

    model = get_model(model_id, log_callback=log_callback)
    tracker = JSONRunTracker(dump_dir="src/dump", run_dir=run_dir)
    tracker.set_user_query(policy_text[:200])
    _safe_log(log_callback, "[graph] 构建工作流...")
    graph = build_workflow(model, tools, tracker=tracker, user_query=policy_text[:200])
    _safe_log(log_callback, "[graph] 工作流构建完成，开始推理...")
    result = await graph.ainvoke({"policy_text": policy_text})
    _safe_log(log_callback, "[graph] 推理完成，生成报告...")
    report_md = result.get("report_md", "") if isinstance(result, dict) else ""
    _safe_log(log_callback, f"[run] 任务完成，报告长度: {len(report_md)} 字符")
    # 将JSON → Markdown → PDF（复用参考/工具）
    json_path = str(tracker.json_path)
    md_path = None
    pdf_path = None
    try:
        from 参考.json_to_markdown import JSONToMarkdownConverter  # type: ignore
        conv = JSONToMarkdownConverter(dump_dir=str(Path(json_path).parent))
        md_path = conv.convert_json_to_markdown(json_path)
    except Exception as e:
        _safe_log(log_callback, f"[export] Markdown导出失败: {e}")
    try:
        from 参考.md2pdf import MarkdownToPDFConverter  # type: ignore
        pdf_conv = MarkdownToPDFConverter(dump_dir=str(Path(json_path).parent), include_toc=False)
        pdf_path = pdf_conv.convert_json_to_pdf_via_markdown(json_path)
    except Exception as e:
        _safe_log(log_callback, f"[export] PDF导出失败: {e}")

    # 复制到运行目录
    try:
        if run_dir:
            rdir = Path(run_dir)
            rdir.mkdir(exist_ok=True)
            # 保存原始report_md
            with open(rdir / "report.md", "w", encoding="utf-8") as f:
                f.write(report_md)
            # 复制转换产物
            if md_path and Path(md_path).exists():
                shutil.copy(md_path, rdir / Path(md_path).name)
            if pdf_path and Path(pdf_path).exists():
                shutil.copy(pdf_path, rdir / Path(pdf_path).name)
    except Exception as e:
        _safe_log(log_callback, f"[export] 复制产物失败: {e}")

    return {"report_md": report_md, "json_path": json_path, "markdown_path": md_path, "pdf_path": pdf_path}


def main():
    parser = argparse.ArgumentParser(description="PoliceAgent: 政策深度解读与影响评估（支持 MCP 工具，可选）")
    parser.add_argument("--policy_file", type=str, default=None, help="包含政策全文的文件路径")
    parser.add_argument("--policy_text", type=str, default=None, help="直接传入的政策全文字符串")
    parser.add_argument("--output", type=str, default="report.md", help="输出的 Markdown 报告文件路径")
    args = parser.parse_args()

    if not args.policy_text and not args.policy_file:
        print("请使用 --policy_text 或 --policy_file 提供政策内容。")
        return

    policy_text = ""
    if args.policy_text:
        policy_text = args.policy_text
    elif args.policy_file:
        with open(args.policy_file, "r", encoding="utf-8") as f:
            policy_text = f.read()

    report_md = asyncio.run(run(policy_text))

    if not report_md:
        print("未生成报告，可能是模型或密钥未正确配置。请设置 LLM_MODEL 以及相应的 API Key（例如 OPENAI_API_KEY）。")
        return

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(report_md)

    print(f"报告已生成: {args.output}")


if __name__ == "__main__":
    main()