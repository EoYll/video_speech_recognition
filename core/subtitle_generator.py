"""
字幕生成模块 — 根据转写结果生成 SRT 字幕文件
"""
import re
from pathlib import Path
import srt
from datetime import timedelta

# 句末标点（中英文）
_SENTENCE_ENDS = re.compile(r'[。！？.!?…~～—\-\—]$')
# 需要在前方加空格的模式：新句子开头（中文/英文大写/数字开头）
_SPACE_BEFORE = re.compile(r'(?<=[。！？.!?…~～])(?=[^\s])')
# 英文单词后接中文需要加空格
_EN_WORD_BEFORE_CN = re.compile(r'(?<=[a-zA-Z])(?=[\u4e00-\u9fff])')
# 中文后接英文单词需要加空格
_CN_BEFORE_EN = re.compile(r'(?<=[\u4e00-\u9fff])(?=[a-zA-Z])')


def smart_spacing(text: str) -> str:
    """
    智能添加空格，使文本更易读

    规则：
    1. 句末标点后加空格（。！？. ! ? 等）
    2. 中英文之间加空格
    3. 逗号后适当加空格（中文逗号后不加，英文逗号后加）
    """
    # 句末标点后加空格
    text = _SPACE_BEFORE.sub(' ', text)
    # 英文 + 中文 之间加空格
    text = _EN_WORD_BEFORE_CN.sub(' ', text)
    # 中文 + 英文 之间加空格
    text = _CN_BEFORE_EN.sub(' ', text)
    # 清理多余空格
    text = re.sub(r' {2,}', ' ', text)
    # 去掉中文标点后的空格（中文逗号、顿号等后面不需要空格）
    text = re.sub(r'(?<=[，、；：])\s+', '', text)
    return text.strip()


def is_sentence_boundary(prev_end: float, curr_start: float, threshold: float = 0.6) -> bool:
    """
    根据时间间隙判断是否为句子边界
    间隙 > threshold 秒 视为新句子
    """
    return (curr_start - prev_end) > threshold


def segments_to_srt(segments: list[dict]) -> str:
    """
    将 Whisper 转写分段转为 SRT 格式内容

    Args:
        segments: Whisper 分段列表 [{start, end, text}, ...]

    Returns:
        SRT 格式的字符串
    """
    subtitle_items = []
    for i, seg in enumerate(segments, start=1):
        start_time = timedelta(seconds=seg["start"])
        end_time = timedelta(seconds=seg["end"])
        text = smart_spacing(seg["text"].strip())

        if not text:
            continue

        subtitle_items.append(
            srt.Subtitle(
                index=i,
                start=start_time,
                end=end_time,
                content=text,
            )
        )

    return srt.compose(subtitle_items)


def generate_srt(
    whisper_result: dict,
    output_dir: str | Path,
    video_name: str = "video",
) -> Path:
    """
    生成 SRT 字幕文件

    Args:
        whisper_result: Whisper 转写结果
        output_dir: 输出目录
        video_name: 视频文件名（用于生成字幕文件名）

    Returns:
        SRT 文件路径
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    srt_content = segments_to_srt(whisper_result["segments"])
    srt_path = output_dir / f"{video_name}.srt"

    with open(srt_path, "w", encoding="utf-8") as f:
        f.write(srt_content)

    print(f"[SRT] 字幕文件已生成: {srt_path.name}")
    return srt_path


def generate_full_text(whisper_result: dict) -> str:
    """
    提取完整的转写文本，段间智能加空格

    Args:
        whisper_result: Whisper 转写结果

    Returns:
        完整文本
    """
    segments = whisper_result.get("segments", [])
    if not segments:
        return whisper_result.get("text", "").strip()

    parts = []
    prev_end = None

    for i, seg in enumerate(segments):
        text = seg["text"].strip()
        if not text:
            continue

        curr_start = seg["start"]

        # 判断是否需要段落分隔
        if prev_end is not None and is_sentence_boundary(prev_end, curr_start):
            parts.append("\n\n")
        elif i > 0 and not text[0].isspace():
            # 短间隙加单空格
            parts.append(" ")

        parts.append(text)
        prev_end = seg["end"]

    full = "".join(parts)
    return smart_spacing(full)


def generate_timeline_text(whisper_result: dict) -> str:
    """
    生成带时间轴的分段文本

    Args:
        whisper_result: Whisper 转写结果

    Returns:
        带时间戳的文本
    """
    lines = []
    prev_end = None
    for seg in whisper_result["segments"]:
        start = seg["start"]
        end = seg["end"]
        text = smart_spacing(seg["text"].strip())
        if text:
            start_str = f"{int(start // 60):02d}:{int(start % 60):02d}"
            end_str = f"{int(end // 60):02d}:{int(end % 60):02d}"
            # 大间隙加空行分隔
            if prev_end is not None and is_sentence_boundary(prev_end, start):
                lines.append("")
            lines.append(f"[{start_str} -> {end_str}] {text}")
            prev_end = end
    return "\n".join(lines)
