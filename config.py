#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置管理模块
负责加载和管理 .env 文件中的配置信息
"""

import os
import json
from typing import Dict, Any, Optional, List
from pathlib import Path
from dataclasses import dataclass

@dataclass
class ModelConfig:
    """模型配置数据类"""
    id: str
    display_name: str
    provider: str
    model_name: str
    api_key_env: str
    base_url_env: str
    description: str
    max_tokens: int
    supports_tools: bool
    api_key: Optional[str] = None
    base_url: Optional[str] = None

class ConfigManager:
    """配置管理器"""
    
    def __init__(self, env_file: str = ".env"):
        self.env_file = Path(env_file)
        self.models: Dict[str, ModelConfig] = {}
        self.default_model_id: str = "openai_gpt4o_mini"
        self.load_config()
    
    def load_config(self):
        """加载配置文件"""
        # 加载 .env 文件
        self._load_env_file()
        
        # 解析模型配置
        self._parse_model_config()
        
        # 设置默认模型
        self.default_model_id = os.getenv("DEFAULT_MODEL", "openai_gpt4o_mini")
    
    def _load_env_file(self):
        """加载 .env 文件到环境变量"""
        if not self.env_file.exists():
            print(f"[config] 配置文件 {self.env_file} 不存在，使用默认配置")
            return
        
        try:
            with open(self.env_file, 'r', encoding='utf-8') as f:
                in_multiline = False
                current_key = None
                current_value_lines = []
                brace_balance = 0

                for raw_line in f:
                    line = raw_line.rstrip("\n")

                    # 处理多行JSON的续行
                    if in_multiline:
                        current_value_lines.append(line)
                        brace_balance += line.count('{') - line.count('}')
                        if brace_balance <= 0:
                            # 结束多行，写入环境
                            value = "\n".join(current_value_lines).strip()
                            if current_key and current_key not in os.environ:
                                os.environ[current_key] = value
                            # 重置状态
                            in_multiline = False
                            current_key = None
                            current_value_lines = []
                            brace_balance = 0
                        continue

                    # 跳过空行与注释
                    striped = line.strip()
                    if not striped or striped.startswith('#'):
                        continue

                    if '=' not in line:
                        continue

                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip()

                    # 如果值以 { 开头但未以 } 结束，进入多行模式（用于JSON）
                    if value.startswith('{') and not value.rstrip().endswith('}'):
                        in_multiline = True
                        current_key = key
                        current_value_lines = [value]
                        brace_balance = value.count('{') - value.count('}')
                        continue

                    # 处理引号
                    if value.startswith('"') and value.endswith('"'):
                        value = value[1:-1]
                    elif value.startswith("'") and value.endswith("'"):
                        value = value[1:-1]

                    # 设置环境变量（如果尚未设置）
                    if key not in os.environ:
                        os.environ[key] = value
        
        except Exception as e:
            print(f"[config] 加载配置文件失败: {e}")
    
    def _parse_model_config(self):
        """解析模型配置"""
        self.models = {}
        model_config_str = os.getenv("MODEL_CONFIG", "").strip()
        
        # 如果没有配置MODEL_CONFIG环境变量，使用默认配置
        if not model_config_str:
            print("[config] 未找到 MODEL_CONFIG 环境变量，使用默认模型配置")
            print("[config] 在 .env 文件中配置 MODEL_CONFIG 来自定义模型选项")
            self.models = self._get_default_models()
            return
        
        try:
            # 处理JSON配置（可能是单行或多行）
            model_config_dict = json.loads(model_config_str)
            
            if not isinstance(model_config_dict, dict):
                raise ValueError("MODEL_CONFIG 必须是一个JSON对象")
            
            if not model_config_dict:
                print("[config] MODEL_CONFIG 为空，使用默认模型配置")
                self.models = self._get_default_models()
                return
            
            print(f"[config] 成功加载自定义模型配置，包含 {len(model_config_dict)} 个模型")
            
            # 转换为 ModelConfig 对象
            for model_id, config in model_config_dict.items():
                if not isinstance(config, dict):
                    print(f"[config] 跳过无效的模型配置: {model_id}")
                    continue
                
                api_key = os.getenv(config.get("api_key_env", ""))
                base_url = os.getenv(config.get("base_url_env", ""))
                
                model_config = ModelConfig(
                    id=model_id,
                    display_name=config.get("display_name", model_id),
                    provider=config.get("provider", "openai").strip().lower(),
                    model_name=config.get("model_name", model_id),
                    api_key_env=config.get("api_key_env", ""),
                    base_url_env=config.get("base_url_env", ""),
                    description=config.get("description", ""),
                    max_tokens=config.get("max_tokens", 4000),
                    supports_tools=config.get("supports_tools", True),
                    api_key=api_key,
                    base_url=base_url
                )
                
                self.models[model_id] = model_config
                
                # 输出配置状态
                status = "configured" if api_key else "missing key"
                print(f"  {status} {model_config.display_name} ({model_id})")
        
        except json.JSONDecodeError as e:
            print(f"[config] MODEL_CONFIG JSON 格式错误: {e}")
            print("[config] 请检查 .env 文件中的 MODEL_CONFIG 是否为有效的JSON格式")
            print("[config] 参考 .env.example 文件查看正确的配置格式")
            self.models = self._get_default_models()
        except Exception as e:
            print(f"[config] 加载模型配置时出错: {e}")
            self.models = self._get_default_models()
    
    def _get_default_model_config(self) -> Dict[str, Any]:
        """获取默认模型配置"""
        return {
            "openai_gpt4o_mini": {
                "display_name": "GPT-4o Mini",
                "provider": "openai",
                "model_name": "gpt-4o-mini",
                "api_key_env": "OPENAI_API_KEY",
                "base_url_env": "OPENAI_BASE_URL",
                "description": "默认 OpenAI 接口配置，可替换模型名和服务地址",
                "max_tokens": 4000,
                "supports_tools": True
            },
            "openai_gpt4o": {
                "display_name": "GPT-4o",
                "provider": "openai",
                "model_name": "gpt-4o",
                "api_key_env": "OPENAI_API_KEY",
                "base_url_env": "OPENAI_BASE_URL",
                "description": "OpenAI 接口配置示例",
                "max_tokens": 4000,
                "supports_tools": True
            }
        }
    
    def _get_default_models(self) -> Dict[str, ModelConfig]:
        """获取默认模型对象"""
        default_config = self._get_default_model_config()
        models = {}
        
        for model_id, config in default_config.items():
            api_key = os.getenv(config.get("api_key_env", ""))
            base_url = os.getenv(config.get("base_url_env", ""))
            
            models[model_id] = ModelConfig(
                id=model_id,
                display_name=config.get("display_name", model_id),
                provider=config.get("provider", "openai"),
                model_name=config.get("model_name", model_id),
                api_key_env=config.get("api_key_env", ""),
                base_url_env=config.get("base_url_env", ""),
                description=config.get("description", ""),
                max_tokens=config.get("max_tokens", 4000),
                supports_tools=config.get("supports_tools", True),
                api_key=api_key,
                base_url=base_url
            )
        
        return models
    
    def get_available_models(self) -> List[ModelConfig]:
        """获取可用的模型列表（有API密钥的）"""
        available = []
        for model in self.models.values():
            if model.api_key:  # 只返回有API密钥的模型
                available.append(model)
        return available
    
    def get_all_models(self) -> List[ModelConfig]:
        """获取所有配置的模型"""
        return list(self.models.values())
    
    def get_model(self, model_id: str) -> Optional[ModelConfig]:
        """根据ID获取模型配置"""
        return self.models.get(model_id)
    
    def get_default_model(self) -> Optional[ModelConfig]:
        """获取默认模型"""
        return self.get_model(self.default_model_id)
    
    def get_model_display_options(self) -> Dict[str, str]:
        """获取前端显示选项 {display_name: model_id}"""
        available_models = self.get_available_models()
        return {model.display_name: model.id for model in available_models}
    
    def validate_model_config(self, model_id: str) -> tuple[bool, str]:
        """验证模型配置"""
        model = self.get_model(model_id)
        if not model:
            return False, f"模型 {model_id} 不存在"
        
        if not model.api_key:
            return False, f"模型 {model.display_name} 缺少API密钥 ({model.api_key_env})"
        
        return True, "配置有效"
    
    def get_config_status(self) -> Dict[str, Any]:
        """获取配置状态信息"""
        total_models = len(self.models)
        available_models = len(self.get_available_models())
        
        status = {
            "config_file_exists": self.env_file.exists(),
            "total_models": total_models,
            "available_models": available_models,
            "default_model": self.default_model_id,
            "models": []
        }
        
        for model in self.models.values():
            model_status = {
                "id": model.id,
                "display_name": model.display_name,
                "provider": model.provider,
                "has_api_key": bool(model.api_key),
                "api_key_env": model.api_key_env,
                "supports_tools": model.supports_tools
            }
            status["models"].append(model_status)
        
        return status

# 全局配置管理器实例
config_manager = ConfigManager()

# 便捷函数
def get_available_models() -> List[ModelConfig]:
    """获取可用模型列表"""
    return config_manager.get_available_models()

def get_model_config(model_id: str) -> Optional[ModelConfig]:
    """获取模型配置"""
    return config_manager.get_model(model_id)

def get_model_display_options() -> Dict[str, str]:
    """获取前端显示选项"""
    return config_manager.get_model_display_options()

def get_default_model() -> Optional[ModelConfig]:
    """获取默认模型"""
    return config_manager.get_default_model()

def reload_config():
    """重新加载配置"""
    global config_manager
    config_manager = ConfigManager()
