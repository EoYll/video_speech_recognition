"""
音频提取模块 — 从视频文件中提取音频
"""
from pathlib import Path

# moviepy v2.x vs v1.x 兼容
try:
    from moviepy import VideoFileClip  # moviepy >= 2.0
except ImportError:
    from moviepy.editor import VideoFileClip  # moviepy < 2.0


def extract_audio(video_path: str | Path, output_dir: str | Path) -> Path:
    """
    从视频中提取音频，保存为 WAV 格式（Whisper 推荐格式）

    Args:
        video_path: 视频文件路径
        output_dir: 输出目录

    Returns:
        提取的音频文件路径
    """
    video_path = Path(video_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    audio_filename = video_path.stem + "_audio.wav"
    audio_path = output_dir / audio_filename

    print(f"[AUDIO] 正在提取音频: {video_path.name} ...")
    with VideoFileClip(str(video_path)) as video:
        audio = video.audio
        if audio is None:
            raise ValueError(f"视频中没有音频轨道: {video_path.name}")
        audio.write_audiofile(
            str(audio_path),
            codec="pcm_s16le",  # 16-bit PCM WAV
            fps=16000,           # 16kHz 采样率（Whisper 推荐）
            logger=None,         # 减少日志输出
        )

    print(f"[OK] 音频提取完成: {audio_path.name}")
    return audio_path
