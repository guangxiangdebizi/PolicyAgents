import streamlit as st
import asyncio
import json
import os
import time
from datetime import datetime
from pathlib import Path
from main import run as run_analysis
import base64

# 导入配置管理
from config import (
    get_available_models, 
    get_model_display_options, 
    get_default_model,
    config_manager
)

# 页面配置
st.set_page_config(
    page_title="政策智能分析系统",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 初始化 session state
if 'analysis_history' not in st.session_state:
    st.session_state.analysis_history = []
if 'current_analysis' not in st.session_state:
    st.session_state.current_analysis = None
if 'analysis_running' not in st.session_state:
    st.session_state.analysis_running = False
if 'selected_model_id' not in st.session_state:
    st.session_state.selected_model_id = None
if 'selected_display_name' not in st.session_state:
    st.session_state.selected_display_name = None
if 'log_messages' not in st.session_state:
    st.session_state.log_messages = []
if 'current_run_dir' not in st.session_state:
    st.session_state.current_run_dir = None

# 加载自定义CSS
def load_css():
    css_file = Path("src/styles.css")
    if css_file.exists():
        with open(css_file, "r", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    else:
        # 内联默认样式
        st.markdown("""
        <style>
        .main-header {
            background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
            padding: 2rem;
            border-radius: 10px;
            margin-bottom: 2rem;
            color: white;
            text-align: center;
        }
        .analysis-card {
            background: #f8f9fa;
            padding: 1.5rem;
            border-radius: 10px;
            border-left: 4px solid #667eea;
            margin: 1rem 0;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .success-message {
            background: #d4edda;
            color: #155724;
            padding: 1rem;
            border-radius: 5px;
            border: 1px solid #c3e6cb;
            margin: 1rem 0;
        }
        .error-message {
            background: #f8d7da;
            color: #721c24;
            padding: 1rem;
            border-radius: 5px;
            border: 1px solid #f5c6cb;
            margin: 1rem 0;
        }
        .stTextArea textarea {
            border-radius: 10px;
            border: 2px solid #e9ecef;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        }
        .stButton > button {
            background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 25px;
            padding: 0.5rem 2rem;
            font-weight: bold;
            transition: all 0.3s ease;
        }
        .stButton > button:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 8px rgba(0,0,0,0.2);
        }
        .sidebar .stSelectbox {
            margin-bottom: 1rem;
        }
        .progress-container {
            background: #f8f9fa;
            padding: 1rem;
            border-radius: 10px;
            margin: 1rem 0;
        }
        </style>
        """, unsafe_allow_html=True)

# 加载自定义JavaScript
def load_js():
    js_file = Path("src/scripts.js")
    if js_file.exists():
        with open(js_file, "r", encoding="utf-8") as f:
            st.markdown(f"<script>{f.read()}</script>", unsafe_allow_html=True)

# 文件下载功能
def get_download_link(content, filename, text="下载文件"):
    """生成文件下载链接"""
    b64 = base64.b64encode(content.encode()).decode()
    href = f'<a href="data:file/markdown;base64,{b64}" download="{filename}" class="download-link">{text}</a>'
    return href

# 日志工具
def append_log(message: str):
    timestamp = datetime.now().strftime("%H:%M:%S")
    entry = f"[{timestamp}] {message}"
    st.session_state.log_messages.append(entry)

def clear_logs():
    st.session_state.log_messages = []

# 检查MCP工具状态
def check_mcp_status():
    """检查MCP配置状态"""
    mcp_file = Path("mcp.json")
    if not mcp_file.exists():
        return False, "MCP配置文件不存在"
    
    try:
        with open(mcp_file, "r", encoding="utf-8") as f:
            config = json.load(f)
            if not config:
                return False, "MCP配置为空"
            return True, f"已配置 {len(config)} 个MCP工具"
    except Exception as e:
        return False, f"MCP配置错误: {str(e)}"

# 保存分析结果
def save_analysis_result(policy_text, result, model_name):
    """保存分析结果到历史记录"""
    analysis_record = {
        "timestamp": datetime.now().isoformat(),
        "policy_text": policy_text[:200] + "..." if len(policy_text) > 200 else policy_text,
        "model": model_name,
        "result": result
    }
    st.session_state.analysis_history.insert(0, analysis_record)
    # 只保留最近10条记录
    if len(st.session_state.analysis_history) > 10:
        st.session_state.analysis_history = st.session_state.analysis_history[:10]

# 初始化会话状态
def init_session_state():
    if 'analysis_history' not in st.session_state:
        st.session_state.analysis_history = []
    if 'current_report' not in st.session_state:
        st.session_state.current_report = None
    if 'analysis_running' not in st.session_state:
        st.session_state.analysis_running = False

# 保存报告为Markdown文件
def save_report_as_markdown(report_content, filename=None):
    if not filename:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"政策分析报告_{timestamp}.md"
    
    # 确保reports目录存在
    reports_dir = Path("reports")
    reports_dir.mkdir(exist_ok=True)
    
    file_path = reports_dir / filename
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(report_content)
    
    return file_path

# 显示分析进度
def show_analysis_progress():
    progress_container = st.container()
    with progress_container:
        st.markdown('<div class="progress-container">', unsafe_allow_html=True)
        st.markdown("### 🔄 分析进行中...")
        
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        # 模拟进度更新
        steps = [
            (20, "🎯 正在进行意图分析..."),
            (40, "🔍 正在分析政策空缺..."),
            (60, "✅ 正在评估积极影响..."),
            (80, "⚠️ 正在识别潜在风险..."),
            (100, "📝 正在生成分析报告...")
        ]
        
        for progress, message in steps:
            progress_bar.progress(progress)
            status_text.text(message)
            # 在实际应用中，这里应该是真实的异步状态更新
        
        st.markdown('</div>', unsafe_allow_html=True)
        return progress_container

# 主应用函数
def main():
    load_css()
    load_js()
    init_session_state()
    
    # 主标题
    st.markdown("""
    <div class="main-header">
        <h1>🏛️ 政策智能分析系统</h1>
        <p>基于 LangGraph 和 MCP 工具的政策深度解读与影响评估平台</p>
    </div>
    """, unsafe_allow_html=True)
    
    # 侧边栏配置
    with st.sidebar:
        st.markdown("### ⚙️ 系统配置")
        
        # 配置状态显示
        config_status = config_manager.get_config_status()
        if config_status["config_file_exists"]:
            st.success(f"✅ 配置文件已加载")
        else:
            st.warning("⚠️ 未找到 .env 配置文件")
        
        st.info(f"📊 可用模型: {config_status['available_models']}/{config_status['total_models']}")
        
        # 动态模型选择
        model_display_options = get_model_display_options()
        
        if model_display_options:
            # 获取默认模型
            default_model = get_default_model()
            default_display_name = None
            if default_model:
                for display_name, model_id in model_display_options.items():
                    if model_id == default_model.id:
                        default_display_name = display_name
                        break
            
            # 找到默认选项的索引
            display_names = list(model_display_options.keys())
            default_index = 0
            if default_display_name and default_display_name in display_names:
                default_index = display_names.index(default_display_name)
            
            selected_display_name = st.selectbox(
                "选择分析模型",
                display_names,
                index=default_index,
                help="不同模型在分析深度和速度上有所差异"
            )
            
            # 获取对应的模型ID
            selected_model_id = model_display_options[selected_display_name]
            
            # 存储到 session_state 中供主内容区域使用
            st.session_state.selected_model_id = selected_model_id
            st.session_state.selected_display_name = selected_display_name
            
            # 设置环境变量
            os.environ["LLM_MODEL"] = selected_model_id

            # 记录日志
            append_log(f"[ui] 已选择模型: {selected_display_name} ({selected_model_id})")
            
            # 显示模型详细信息
            selected_model_config = config_manager.get_model(selected_model_id)
            if selected_model_config:
                with st.expander("模型详情"):
                    st.write(f"**提供商**: {selected_model_config.provider}")
                    st.write(f"**模型名称**: {selected_model_config.model_name}")
                    st.write(f"**描述**: {selected_model_config.description}")
                    st.write(f"**最大令牌**: {selected_model_config.max_tokens:,}")
                    st.write(f"**支持工具**: {'✅' if selected_model_config.supports_tools else '❌'}")
                    
                    # API密钥状态
                    if selected_model_config.api_key:
                        st.success("🔑 API密钥已配置")
                    else:
                        st.error(f"❌ 缺少API密钥: {selected_model_config.api_key_env}")
        else:
            st.error("❌ 没有可用的模型配置")
            st.info("请检查 .env 文件中的模型配置和API密钥")
            selected_model_id = None
        
        # API密钥配置提示
        st.markdown("### 🔑 API 密钥配置")
        api_key_status = st.empty()
        
        # 使用 session_state 中的模型ID
        current_model_id = st.session_state.get('selected_model_id')
        if current_model_id and model_display_options:
            selected_model_config = config_manager.get_model(current_model_id)
            if selected_model_config:
                if selected_model_config.api_key:
                    api_key_status.success(f"✅ {selected_model_config.provider} API 密钥已配置")
                else:
                    api_key_status.error(f"❌ 请设置 {selected_model_config.api_key_env} 环境变量")
            else:
                api_key_status.warning("⚠️ 无法获取模型配置信息")
        else:
            api_key_status.warning("⚠️ 请先选择有效的模型")
        
        # MCP工具状态
        st.markdown("### 🛠️ MCP 工具状态")
        mcp_file = Path("mcp.json")
        if mcp_file.exists():
            try:
                with open(mcp_file, "r", encoding="utf-8") as f:
                    mcp_config = json.load(f)
                if mcp_config:
                    st.success(f"✅ 已配置 {len(mcp_config)} 个 MCP 工具")
                    with st.expander("查看配置详情"):
                        st.json(mcp_config)
                else:
                    st.info("ℹ️ MCP 配置文件为空，将使用基础功能")
            except:
                st.warning("⚠️ MCP 配置文件格式错误")
        else:
            st.info("ℹ️ 未找到 MCP 配置文件")
        
        # 分析历史
        st.markdown("### 📚 分析历史")
        if st.session_state.analysis_history:
            for i, analysis in enumerate(reversed(st.session_state.analysis_history[-5:])):
                with st.expander(f"分析 {len(st.session_state.analysis_history) - i}"):
                    st.text(f"时间: {analysis['timestamp']}")
                    st.text(f"政策摘要: {analysis['policy_summary'][:100]}...")
                    if st.button(f"查看报告 {len(st.session_state.analysis_history) - i}", key=f"view_{i}"):
                        st.session_state.current_report = analysis['report']
                        st.rerun()
        else:
            st.info("暂无分析历史")
    
    # 主内容区域
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("### 📄 政策文本输入")
        
        # 输入方式选择
        input_method = st.radio(
            "选择输入方式",
            ["直接输入", "文件上传"],
            horizontal=True
        )
        
        policy_text = ""
        
        if input_method == "直接输入":
            policy_text = st.text_area(
                "请输入政策全文",
                height=300,
                placeholder="请在此处粘贴或输入需要分析的政策文本...",
                help="支持复制粘贴完整的政策文档内容",
                key="policy_input"
            )
        else:
            uploaded_file = st.file_uploader(
                "上传政策文档",
                type=['txt', 'md', 'docx'],
                help="支持 TXT、Markdown 和 Word 文档格式"
            )
            
            if uploaded_file is not None:
                try:
                    if uploaded_file.type == "text/plain":
                        policy_text = str(uploaded_file.read(), "utf-8")
                    elif uploaded_file.type == "text/markdown":
                        policy_text = str(uploaded_file.read(), "utf-8")
                    else:
                        st.warning("暂不支持该文件格式，请使用 TXT 或 Markdown 文件")
                    
                    if policy_text:
                        st.success(f"文件上传成功！文本长度: {len(policy_text)} 字符")
                        with st.expander("预览上传内容"):
                            st.text(policy_text[:500] + "..." if len(policy_text) > 500 else policy_text)
                except Exception as e:
                    st.error(f"文件读取失败: {str(e)}")
        
        # 分析按钮
        col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 2])
        
        with col_btn1:
            analyze_button = st.button(
                "🚀 开始分析",
                type="primary",
                disabled=not policy_text.strip() or st.session_state.analysis_running,
                use_container_width=True
            )
        
        with col_btn2:
            if st.button("🗑️ 清空内容", use_container_width=True):
                st.session_state.current_report = None
                if 'policy_input' in st.session_state:
                    del st.session_state['policy_input']
                st.rerun()
    
    with col2:
        st.markdown("### 💡 使用提示")
        st.markdown("""
        <div class="analysis-card">
        <h4>📋 分析内容包括：</h4>
        <ul>
            <li>🎯 <strong>意图分析</strong>：政策目标与价值取向</li>
            <li>🔍 <strong>空缺填补</strong>：弥补的政策空白</li>
            <li>✅ <strong>积极影响</strong>：预期的正面效果</li>
            <li>⚠️ <strong>风险识别</strong>：潜在的负面影响</li>
        </ul>
        </div>
        
        <div class="analysis-card">
        <h4>⚡ 功能特色：</h4>
        <ul>
            <li>🤖 多Agent并发分析</li>
            <li>🛠️ 可选MCP工具增强</li>
            <li>📊 结构化报告输出</li>
            <li>💾 一键保存Markdown</li>
        </ul>
        </div>
        """, unsafe_allow_html=True)
        
        # 实时状态显示
        if st.session_state.analysis_running:
            st.markdown("""
            <div class="progress-container">
                <h4>🔄 分析状态</h4>
                <p>正在进行深度分析，请稍候...</p>
            </div>
            """, unsafe_allow_html=True)
    
    # 分析执行
    if analyze_button and policy_text.strip():
        st.session_state.analysis_running = True
        clear_logs()
        append_log("[ui] 点击开始分析")
        # 建立运行目录 runs/YYYYmmdd_HHMMSS_model
        run_base = Path("runs")
        run_base.mkdir(exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        model_id_for_dir = (st.session_state.get('selected_model_id') or 'default').replace(':', '_')
        run_dir = run_base / f"{ts}_{model_id_for_dir}"
        run_dir.mkdir(exist_ok=True)
        st.session_state.current_run_dir = str(run_dir)
        append_log(f"[io] 运行目录: {run_dir}")
        
        # 显示实时进度
        progress_placeholder = st.empty()
        status_placeholder = st.empty()
        log_placeholder = st.empty()
        
        try:
            with progress_placeholder.container():
                st.markdown("### 🔄 分析进行中...")
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                # 模拟进度更新
                steps = [
                    (20, "🎯 正在进行意图分析..."),
                    (40, "🔍 正在分析政策空缺..."),
                    (60, "✅ 正在评估积极影响..."),
                    (80, "⚠️ 正在识别潜在风险..."),
                    (100, "📝 正在生成分析报告...")
                ]
                
                for progress, message in steps:
                    progress_bar.progress(progress)
                    status_text.text(message)
                    time.sleep(0.5)
            
            # 执行分析，传递模型ID，并将日志回调绑定到UI
            selected_model_id = st.session_state.get('selected_model_id')
            if selected_model_id:
                result_obj = asyncio.run(run_analysis(policy_text.strip(), model_id=selected_model_id, log_callback=append_log, run_dir=str(run_dir)))
            else:
                result_obj = asyncio.run(run_analysis(policy_text.strip(), log_callback=append_log, run_dir=str(run_dir)))
            
            # 清除进度显示
            progress_placeholder.empty()
            
            if result_obj and isinstance(result_obj, dict) and result_obj.get('report_md'):
                st.session_state.current_report = result_obj.get('report_md')
                
                # 添加到历史记录
                model_name = st.session_state.get('selected_display_name', '未知模型')
                analysis_record = {
                    'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    'policy_summary': policy_text[:200],
                    'model': model_name,
                    'report': st.session_state.current_report
                }
                st.session_state.analysis_history.append(analysis_record)
                
                # 保存日志与报告
                try:
                    run_dir = Path(st.session_state.current_run_dir or "runs")
                    run_dir.mkdir(exist_ok=True)
                    # 保存日志
                    log_file = run_dir / "run.log"
                    with open(log_file, "w", encoding="utf-8") as lf:
                        lf.write("\n".join(st.session_state.log_messages))
                    # 保存报告
                    rpt_file = run_dir / "report.md"
                    with open(rpt_file, "w", encoding="utf-8") as rf:
                        rf.write(st.session_state.current_report)
                    # 如果有转换产物，复制路径提示
                    if result_obj.get('json_path'):
                        append_log(f"[export] JSON 已生成: {result_obj['json_path']}")
                    if result_obj.get('markdown_path'):
                        append_log(f"[export] Markdown 已生成: {result_obj['markdown_path']}")
                    if result_obj.get('pdf_path'):
                        append_log(f"[export] PDF 已生成: {result_obj['pdf_path']}")
                    append_log(f"[io] 日志已保存: {log_file}")
                    append_log(f"[io] 报告已保存: {rpt_file}")
                except Exception as io_err:
                    append_log(f"[io] 保存文件失败: {io_err}")

                # 显示成功消息
                st.markdown("""
                <div class="success-message">
                    ✅ <strong>分析完成！</strong> 报告已生成，您可以查看详细内容并保存为 Markdown 文件。
                </div>
                """, unsafe_allow_html=True)
                
                # 添加庆祝动画
                st.balloons()
                
            else:
                st.markdown("""
                <div class="error-message">
                    ❌ <strong>分析失败</strong> 请检查API密钥配置和网络连接。
                </div>
                """, unsafe_allow_html=True)
                
        except Exception as e:
            progress_placeholder.empty()
            st.markdown(f"""
            <div class="error-message">
                ❌ <strong>分析过程中出现错误：</strong> {str(e)}
            </div>
            """, unsafe_allow_html=True)
            
            # 显示详细错误信息
            with st.expander("查看详细错误信息"):
                st.exception(e)
            
            # 如果是配置相关错误，提供帮助信息
            if "API密钥" in str(e) or "api_key" in str(e).lower():
                st.info("💡 请检查 .env 文件中的API密钥配置")
            elif "模型配置" in str(e):
                st.info("💡 请检查 .env 文件中的模型配置")
        
        finally:
            st.session_state.analysis_running = False
    
    # 显示分析结果
    if st.session_state.current_report:
        st.markdown("---")
        st.markdown("### 📊 分析结果")
        
        # 保存按钮
        col_save1, col_save2, col_save3 = st.columns([1, 1, 2])
        
        with col_save1:
            if st.button("💾 保存为 Markdown", use_container_width=True):
                try:
                    file_path = save_report_as_markdown(st.session_state.current_report)
                    st.success(f"✅ 报告已保存至: {file_path}")
                except Exception as e:
                    st.error(f"❌ 保存失败: {str(e)}")
        
        with col_save2:
            # 下载按钮
            st.download_button(
                label="📥 下载报告",
                data=st.session_state.current_report,
                file_name=f"政策分析报告_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                mime="text/markdown",
                use_container_width=True
            )
        
        with col_save3:
            # 重新分析按钮
            if st.button("🔄 重新分析", use_container_width=True):
                st.session_state.current_report = None
                st.rerun()
        
        # 显示报告内容
        st.markdown("#### 📋 报告内容")
        
        # 添加复制功能
        col_copy1, col_copy2 = st.columns([3, 1])
        with col_copy2:
            if st.button("📋 复制内容"):
                st.success("请手动复制下方内容")
        
        # 报告内容展示
        st.markdown('<div class="analysis-card">', unsafe_allow_html=True)
        st.markdown(st.session_state.current_report)
        st.markdown('</div>', unsafe_allow_html=True)

        # 运行日志展示
        st.markdown("#### 🧾 运行日志")
        with st.expander("查看实时日志", expanded=False):
            # 简单刷新日志视图
            log_text = "\n".join(st.session_state.log_messages[-500:])
            st.text(log_text if log_text else "(暂无日志)")
    
    # 实时状态栏
    if st.session_state.analysis_running:
        st.markdown("""
        <div style="position: fixed; bottom: 20px; right: 20px; background: #667eea; color: white; padding: 10px 20px; border-radius: 25px; z-index: 1000;">
            <span>🔄 分析进行中...</span>
        </div>
        """, unsafe_allow_html=True)
    
    # 页脚
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; color: #666; padding: 1rem;">
        <p>🏛️ 政策智能分析系统 | 基于 LangGraph + MCP 技术栈</p>
        <p>💡 提示: 支持快捷键操作 - Ctrl+Enter 开始分析，Ctrl+S 保存报告，Esc 清空结果</p>
        <p><a href="https://github.com/langchain-ai/langgraph" target="_blank">LangGraph</a> × 
        <a href="https://github.com/langchain-ai/langchain-mcp-adapters" target="_blank">MCP Adapters</a></p>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()