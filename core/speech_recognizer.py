"""
语音识别模块 — 使用 OpenAI Whisper 进行语音转文字
优先使用 GPU (CUDA)，自动回退 CPU
"""
from pathlib import Path
import wave
import whisper
import torch
from config import load_config


def get_device() -> tuple[str, str]:
    """
    检测最佳可用设备

    Returns:
        (device_type, device_name) 如 ("cuda", "NVIDIA GeForce RTX 3060") 或 ("cpu", "Intel Core i7")
    """
    if torch.cuda.is_available():
        device = "cuda"
        name = torch.cuda.get_device_name(0)
    else:
        device = "cpu"
        name = "CPU"
    return device, name


def get_audio_duration(audio_path: str | Path) -> float:
    """获取音频时长（秒）"""
    audio_path = Path(audio_path)
    try:
        with wave.open(str(audio_path), "r") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate()
            return frames / rate if rate > 0 else 0
    except Exception:
        return 0  # 无法读取时返回 0


def load_model(model_size: str | None = None, progress_callback=None):
    """
    加载 Whisper 模型（优先 GPU）

    Args:
        model_size: 模型大小 (tiny/base/small/medium/large)
        progress_callback: 进度回调 callback(message: str)

    Returns:
        (model, device_type, device_name)
    """
    if model_size is None:
        config = load_config()
        model_size = config["whisper"]["model_size"]

    device, device_name = get_device()

    if progress_callback:
        progress_callback(f"正在加载 Whisper 模型 ({model_size})，使用 {device.upper()}: {device_name} ...")

    print(f"[LOAD] 正在加载 Whisper 模型: {model_size}，设备: {device} ({device_name}) ...")

    # 强制使用检测到的设备
    model = whisper.load_model(model_size, device=device)

    print(f"[OK] 模型加载完成: {model_size} ({device})")
    if progress_callback:
        progress_callback(f"[OK] 模型加载完成 ({device.upper()})")

    return model, device, device_name


def transcribe_audio(
    audio_path: str | Path,
    model=None,
    model_size: str | None = None,
    language: str | None = None,
    progress_callback=None,
) -> dict:
    """
    将音频文件转写为文字

    Args:
        audio_path: 音频文件路径
        model: 已加载的 Whisper 模型（可选，不传则自动加载）
        model_size: 模型大小
        language: 语言代码（如 "zh"，None = 自动检测）
        progress_callback: 进度回调函数 callback(percent: int, message: str)

    Returns:
        Whisper 转写结果 dict，包含:
        - text: 完整文本
        - segments: 分段列表 [{start, end, text}, ...]
        - language: 检测到的语言
    """
    audio_path = Path(audio_path)

    if model is None:
        model, _, _ = load_model(model_size)

    if language is None:
        config = load_config()
        language = config["whisper"].get("language", "")
        if language == "":
            language = None

    # 获取音频时长用于进度估算
    duration = get_audio_duration(audio_path)
    if duration > 0:
        mins = int(duration // 60)
        secs = int(duration % 60)
        dur_str = f"{mins}分{secs}秒" if mins > 0 else f"{secs}秒"
    else:
        dur_str = "未知时长"

    if progress_callback:
        progress_callback(10, f"正在进行语音识别（音频 {dur_str}）...")

    print(f"[REC] 正在转写音频: {audio_path.name} ({dur_str}) ...")

    transcribe_options = {
        "task": "transcribe",
        "verbose": False,
        "fp16": (model.device.type == "cuda"),  # GPU 用 FP16 加速，CPU 用 FP32
    }
    if language:
        transcribe_options["language"] = language

    result = model.transcribe(str(audio_path), **transcribe_options)

    if progress_callback:
        progress_callback(90, f"语音识别完成，共 {len(result['segments'])} 个分段")

    print(f"[OK] 转写完成: 共 {len(result['segments'])} 个分段")
    return result
