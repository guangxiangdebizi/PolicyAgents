#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
政策智能分析系统启动脚本
运行 Streamlit 应用的便捷脚本
"""

import subprocess
import sys
import os
from pathlib import Path

def check_dependencies():
    """检查必要的依赖是否已安装"""
    required_packages = [
        'streamlit',
        'langgraph', 
        'langchain',
        'langchain-mcp-adapters'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print(f"❌ 缺少以下依赖包: {', '.join(missing_packages)}")
        print("请运行以下命令安装依赖:")
        print(f"pip install {' '.join(missing_packages)}")
        return False
    
    print("✅ 所有依赖包已安装")
    return True

def check_files():
    """检查必要的文件是否存在"""
    required_files = [
        'app.py',
        'main.py',
        'requirements.txt',
        'mcp.json',
        'src/styles.css',
        'src/scripts.js'
    ]
    
    missing_files = []
    
    for file_path in required_files:
        if not Path(file_path).exists():
            missing_files.append(file_path)
    
    if missing_files:
        print(f"❌ 缺少以下文件: {', '.join(missing_files)}")
        return False
    
    print("✅ 所有必要文件已存在")
    return True

def setup_environment():
    """设置环境变量提示"""
    env_vars = {
        'OPENAI_API_KEY': 'OpenAI API密钥',
        'ANTHROPIC_API_KEY': 'Anthropic API密钥'
    }
    
    missing_env = []
    
    for var, desc in env_vars.items():
        if not os.getenv(var):
            missing_env.append(f"{var} ({desc})")
    
    if missing_env:
        print("⚠️ 建议设置以下环境变量:")
        for var in missing_env:
            print(f"  - {var}")
        print("\n您可以在系统环境变量中设置，或创建 .env 文件")
        print("示例 .env 文件内容:")
        print("OPENAI_API_KEY=your_openai_api_key_here")
        print("ANTHROPIC_API_KEY=your_anthropic_api_key_here")
        print()
    else:
        print("✅ 环境变量配置完整")

def run_streamlit():
    """启动 Streamlit 应用"""
    print("🚀 启动政策智能分析系统...")
    print("📱 应用将在浏览器中自动打开")
    print("🔗 如果没有自动打开，请访问: http://localhost:8501")
    print("⏹️ 按 Ctrl+C 停止应用")
    print("-" * 50)
    
    try:
        # 启动 Streamlit 应用
        subprocess.run([
            sys.executable, 
            "-m", 
            "streamlit", 
            "run", 
            "app.py",
            "--server.port=8501",
            "--server.address=localhost",
            "--browser.gatherUsageStats=false"
        ], check=True)
    except KeyboardInterrupt:
        print("\n👋 应用已停止")
    except subprocess.CalledProcessError as e:
        print(f"❌ 启动失败: {e}")
        return False
    except FileNotFoundError:
        print("❌ 未找到 Streamlit，请先安装: pip install streamlit")
        return False
    
    return True

def main():
    """主函数"""
    print("🏛️ 政策智能分析系统启动检查")
    print("=" * 50)
    
    # 检查依赖
    if not check_dependencies():
        return
    
    # 检查文件
    if not check_files():
        return
    
    # 环境变量提示
    setup_environment()
    
    print("=" * 50)
    
    # 启动应用
    run_streamlit()

if __name__ == "__main__":
    main()