"""规则配置加载模块"""
import os
import yaml
from typing import Dict, Any, List

_CONFIG_PATH = os.path.join(os.path.dirname(__file__), 'rules_config.yaml')
_config_cache = None


def load_config() -> Dict[str, Any]:
    """加载规则配置文件"""
    global _config_cache
    if _config_cache is None:
        with open(_CONFIG_PATH, 'r', encoding='utf-8') as f:
            _config_cache = yaml.safe_load(f)
    return _config_cache


def get_config() -> Dict[str, Any]:
    """获取完整配置"""
    return load_config()


def get_pathogen_whitelist() -> Dict[str, List[str]]:
    """获取病原菌白名单"""
    return load_config().get('pathogen_whitelist', {})


def get_alert_threshold(level: str) -> Dict[str, Any]:
    """获取指定预警级别的阈值配置"""
    levels = load_config().get('alert_levels', {})
    return levels.get(level, {})


def get_scoring_config() -> Dict[str, Any]:
    """获取评分配置"""
    return load_config().get('scoring', {})


def get_simulation_config() -> Dict[str, Any]:
    """获取仿真配置"""
    return load_config().get('simulation', {})


def get_validation_config() -> Dict[str, Any]:
    """获取数据验证配置"""
    return load_config().get('validation', {})