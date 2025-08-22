# 🏛️ 政策智能分析系统

基于 LangGraph + LangChain + MCP 的政策文本深度分析工具，提供极致的用户交互体验。

## ✨ 功能特性

### 🤖 智能分析引擎
- **并发分析**: 三个专业 Agent 并发工作，提高分析效率
- **政策空缺分析**: 深度解读新政策弥补的原有政策空缺
- **积极影响评估**: 全面评估政策带来的正面影响
- **消极影响识别**: 识别潜在风险和负面影响
- **综合报告生成**: 自动生成 Markdown 格式的专业分析报告

### 🔧 MCP 工具集成
- **灵活配置**: 通过 `mcp.json` 配置外部工具
- **动态加载**: 自动检测和加载 MCP 工具
- **无工具运行**: 即使未配置 MCP 工具也能正常工作

### 🎨 极致用户体验
- **现代化界面**: 基于 Streamlit 的响应式设计
- **实时进度**: 分析过程可视化进度条
- **多种输入方式**: 支持直接输入和文件上传
- **历史记录**: 自动保存分析历史
- **快捷键支持**: Ctrl+Enter 开始分析，Ctrl+S 保存报告
- **主题切换**: 支持明暗主题切换
- **自动保存**: 输入内容自动保存到本地

### 📱 交互增强
- **按钮波纹效果**: 现代化的按钮交互反馈
- **平滑滚动**: 页面内平滑滚动体验
- **工具提示**: 智能提示信息
- **加载动画**: 优雅的页面加载动画
- **状态指示**: 实时显示系统状态

## 🚀 快速开始

### 1. 环境准备

```bash
# 克隆或下载项目
cd PolicyAgents

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置文件设置

复制示例配置文件并根据需要修改：
```bash
cp .env.example .env
```

编辑 `.env` 文件，配置你需要使用的模型：
```env
# OpenAI 配置
OPENAI_API_KEY=your-openai-api-key
OPENAI_API_URL=https://api.openai.com/v1

# Anthropic 配置
ANTHROPIC_API_KEY=your-anthropic-api-key
ANTHROPIC_API_URL=https://api.anthropic.com

# 其他厂商配置...

# 模型配置 (JSON格式)
AVAILABLE_MODELS=[
  {
    "id": "gpt-4",
    "name": "GPT-4",
    "provider": "OpenAI",
    "model_name": "gpt-4",
    "description": "OpenAI GPT-4 模型",
    "api_key_env": "OPENAI_API_KEY",
    "api_url_env": "OPENAI_API_URL",
    "max_tokens": 4096,
    "supports_tools": true
  }
]
```

### 3. 配置 MCP 工具（可选）

编辑 `mcp.json` 文件添加 MCP 工具配置：

```json
{
  "tool_name": {
    "command": "tool_command",
    "args": ["arg1", "arg2"]
  }
}
```

### 4. 启动应用

```bash
# 使用启动脚本（推荐）
python run_app.py

# 或直接启动 Streamlit
streamlit run app.py
```

应用将在浏览器中自动打开：http://localhost:8501

## 📁 项目结构

```
PolicyAgents/
├── app.py              # Streamlit 前端应用
├── main.py             # 核心分析逻辑
├── run_app.py          # 启动脚本
├── requirements.txt    # 依赖包列表
├── mcp.json           # MCP 工具配置
├── README.md          # 项目说明
└── src/               # 前端资源
    ├── styles.css     # 自定义样式
    └── scripts.js     # 交互脚本
```

## 🎯 使用指南

### 基本使用流程

1. **输入政策文本**
   - 直接在文本框中输入或粘贴政策内容
   - 或上传 `.txt`、`.md` 格式的文件

2. **选择 AI 模型**
   - 在侧边栏选择合适的 AI 模型
   - 推荐使用 `openai:gpt-4o-mini` 获得最佳性价比

3. **开始分析**
   - 点击 "🚀 开始分析" 按钮
   - 或使用快捷键 `Ctrl+Enter`

4. **查看结果**
   - 实时查看分析进度
   - 分析完成后查看详细报告

5. **保存报告**
   - 点击 "💾 保存报告" 下载 Markdown 文件
   - 或使用快捷键 `Ctrl+S`

### 高级功能

- **历史记录**: 在侧边栏查看和重新加载历史分析
- **主题切换**: 点击右下角月亮/太阳图标切换主题
- **快捷操作**: 使用 `Esc` 键快速清空结果
- **自动保存**: 输入内容会自动保存，刷新页面后可恢复

## 🔧 技术架构

### 核心技术栈
- **LangGraph**: 工作流编排和状态管理
- **LangChain**: AI 模型集成和工具链
- **MCP (Model Context Protocol)**: 外部工具集成
- **Streamlit**: 前端界面框架
- **AsyncIO**: 异步并发处理

### 工作流设计

```mermaid
graph TD
    A[政策文本输入] --> B[意图分析]
    B --> C[并发分析阶段]
    C --> D[政策空缺分析]
    C --> E[积极影响分析]
    C --> F[消极影响分析]
    D --> G[报告生成]
    E --> G
    F --> G
    G --> H[Markdown 输出]
```

### Agent 架构

每个分析 Agent 都是独立的 ReAct Agent，具备：
- **推理能力**: 基于大语言模型的深度分析
- **工具使用**: 可选的 MCP 工具集成
- **专业领域**: 专注特定分析维度

## 🛠️ 自定义配置

### 模型配置详解

`.env` 文件中的 `AVAILABLE_MODELS` 支持配置多个模型厂商：

```env
AVAILABLE_MODELS=[
  {
    "id": "gpt-4",
    "name": "GPT-4 Turbo",
    "provider": "OpenAI",
    "model_name": "gpt-4-turbo-preview",
    "description": "OpenAI 最新的 GPT-4 模型",
    "api_key_env": "OPENAI_API_KEY",
    "api_url_env": "OPENAI_API_URL",
    "max_tokens": 4096,
    "temperature": 0.7,
    "supports_tools": true
  },
  {
    "id": "claude-3",
    "name": "Claude 3 Sonnet",
    "provider": "Anthropic",
    "model_name": "claude-3-sonnet-20240229",
    "description": "Anthropic Claude 3 Sonnet 模型",
    "api_key_env": "ANTHROPIC_API_KEY",
    "api_url_env": "ANTHROPIC_API_URL",
    "max_tokens": 4096,
    "temperature": 0.7,
    "supports_tools": true
  },
  {
    "id": "deepseek-chat",
    "name": "DeepSeek Chat",
    "provider": "DeepSeek",
    "model_name": "deepseek-chat",
    "description": "DeepSeek 对话模型",
    "api_key_env": "DEEPSEEK_API_KEY",
    "api_url_env": "DEEPSEEK_API_URL",
    "max_tokens": 4096,
    "temperature": 0.7,
    "supports_tools": true
  }
]
```

**配置字段说明：**
- `id`: 模型的唯一标识符
- `name`: 前端显示的模型名称
- `provider`: 模型提供商名称
- `model_name`: 实际调用的模型名称
- `description`: 模型描述信息
- `api_key_env`: API 密钥对应的环境变量名
- `api_url_env`: API URL 对应的环境变量名
- `max_tokens`: 最大令牌数
- `temperature`: 温度参数（可选）
- `supports_tools`: 是否支持工具调用

### MCP 工具配置

在 `mcp.json` 中配置你的 MCP 工具：

```json
{
  "mcpServers": {
    "filesystem": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem", "/path/to/allowed/files"],
      "env": {}
    }
  }
}
```

### 修改 AI 模型

在 `main.py` 中修改 `get_model()` 函数的默认模型：

```python
def get_model(model_name: str = "openai:gpt-4o-mini"):
    # 修改默认模型
    pass
```

### 添加新的分析维度

1. 在 `main.py` 中创建新的 Agent 函数
2. 在 `analysis_node` 中添加并发调用
3. 更新报告生成逻辑

### 自定义样式

编辑 `src/styles.css` 文件自定义界面样式：

```css
/* 自定义主题色 */
:root {
    --primary-color: #your-color;
    --secondary-color: #your-color;
}
```

### 添加交互功能

在 `src/scripts.js` 中添加自定义 JavaScript 功能。

## 🔍 故障排除

### 常见问题

1. **分析失败**
   - 检查 API 密钥是否正确配置
   - 确认网络连接正常
   - 查看错误详情展开器

2. **MCP 工具无法加载**
   - 检查 `mcp.json` 格式是否正确
   - 确认工具命令路径有效
   - 查看控制台错误信息

3. **界面显示异常**
   - 清除浏览器缓存
   - 检查 CSS/JS 文件是否存在
   - 尝试刷新页面

### 调试模式

启动时添加调试参数：

```bash
streamlit run app.py --logger.level=debug
```

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

### 开发环境设置

```bash
# 安装开发依赖
pip install -r requirements.txt

# 运行测试
python -m pytest tests/

# 代码格式化
black .
flake8 .
```

## 📄 许可证

MIT License - 详见 LICENSE 文件

## 🙏 致谢

- [LangGraph](https://github.com/langchain-ai/langgraph) - 工作流编排框架
- [LangChain](https://github.com/langchain-ai/langchain) - AI 应用开发框架
- [Streamlit](https://streamlit.io/) - 快速 Web 应用框架
- [MCP](https://github.com/anthropics/mcp) - 模型上下文协议

---

**🏛️ 政策智能分析系统** - 让政策分析更智能、更高效！