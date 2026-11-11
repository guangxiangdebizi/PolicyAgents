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

ROOT = Path(__file__).resolve().parent

def check_dependencies():
    """检查必要的依赖是否已安装"""
    required_packages = [
        'streamlit',
        'langgraph', 
        'langchain',
        'langchain-mcp-adapters',
        'langchain-openai',
        'langchain-anthropic',
        'reportlab'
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
        'src/styles.css',
        'src/scripts.js'
    ]
    
    missing_files = []
    
    for file_path in required_files:
        if not (ROOT / file_path).exists():
            missing_files.append(file_path)
    
    if missing_files:
        print(f"❌ 缺少以下文件: {', '.join(missing_files)}")
        return False
    
    print("✅ 所有必要文件已存在")
    return True

def setup_environment():
    """设置环境变量提示"""
    from config import ConfigManager
    manager = ConfigManager(str(ROOT / '.env'))
    if not manager.get_available_models():
        print("尚未配置可用模型。请复制 .env.example 为 .env，填写所选模型的 API 密钥。")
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
        ], check=True, cwd=ROOT)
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
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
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
