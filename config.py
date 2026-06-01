"""
全局配置管理 — 兼容开发环境和 PyInstaller 打包
"""
import os
import sys
import json
from pathlib import Path


def _get_app_dir() -> Path:
    """获取应用根目录（兼容开发环境和 PyInstaller 打包）"""
    if getattr(sys, 'frozen', False):
        # PyInstaller 打包后：exe 所在目录
        return Path(sys.executable).parent
    else:
        # 开发环境：config.py 所在目录的父目录
        return Path(__file__).parent


APP_DIR = _get_app_dir()
CONFIG_DIR = APP_DIR / "config"
CONFIG_FILE = CONFIG_DIR / "settings.json"
OUTPUT_DIR = APP_DIR / "output"
DOWNLOAD_DIR = OUTPUT_DIR / "downloads"

DEFAULT_CONFIG = {
    "llm": {
        "api_key": "",
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-3.5-turbo",
    },
    "whisper": {
        "model_size": "base",  # tiny / base / small / medium / large
        "language": "zh",      # 空字符串 = 自动检测
    },
    "output": {
        "dir": str(OUTPUT_DIR),
    },
    "translate": {
        "target_lang": "en",        # 目标翻译语言
        "bilingual": True,          # 是否生成双语字幕
    },
    "download": {
        "format": "best[height<=1080]/best",  # 下载格式
        "output_dir": str(DOWNLOAD_DIR),
    },
    "subtitle_style": {
        "theme": "default",         # 预设主题名
        "font_name": "Microsoft YaHei",
        "font_size": 48,
        "primary_color": "#FFFFFF",
        "outline_color": "#000000",
        "outline_width": 2.5,
        "shadow_width": 1.5,
        "alignment": 2,
        "margin_v": 60,
    },
    "appearance": {
        "theme": "system",  # system / light / dark
    },
}


def load_config() -> dict:
    """加载配置，不存在则创建默认配置"""
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            saved = json.load(f)
        # 深度合并，确保新字段有默认值
        return _deep_merge(DEFAULT_CONFIG, saved)
    else:
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG.copy()


def save_config(config: dict) -> None:
    """保存配置到文件"""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


def _deep_merge(base: dict, override: dict) -> dict:
    """深度合并两个字典"""
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result
