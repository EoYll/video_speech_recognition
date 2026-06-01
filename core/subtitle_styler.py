"""
字幕样式模块 — 生成 ASS/SSA 高级字幕，支持自定义样式
支持：字体、大小、颜色、描边、阴影、位置、透明度等
"""
from pathlib import Path
import re

# ASS 头部模板
ASS_HEADER_TEMPLATE = """[Script Info]
; 由视频语音识别工具生成
Title: {title}
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: None
PlayResX: {play_res_x}
PlayResY: {play_res_y}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
{styles}

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
{events}
"""

# 预设样式主题
PRESET_THEMES = {
    "default": {
        "name": "默认白字黑边",
        "font_name": "Microsoft YaHei",
        "font_size": 48,
        "primary_color": "&H00FFFFFF",    # 白色
        "outline_color": "&H00000000",    # 黑色
        "back_color": "&H80000000",       # 半透明黑底
        "outline": 2.5,
        "shadow": 1.5,
        "alignment": 2,                    # 底部居中
        "margin_v": 60,
        "play_res_x": 1920,
        "play_res_y": 1080,
    },
    "cyberpunk": {
        "name": "赛博朋克黄字紫边",
        "font_name": "Consolas",
        "font_size": 44,
        "primary_color": "&H0000FFFF",    # 黄色
        "outline_color": "&H00FF00FF",    # 紫色描边
        "back_color": "&H80000000",
        "outline": 3.0,
        "shadow": 2.0,
        "alignment": 2,
        "margin_v": 60,
        "play_res_x": 1920,
        "play_res_y": 1080,
    },
    "anime": {
        "name": "动漫风格白字蓝边",
        "font_name": "Microsoft YaHei",
        "font_size": 52,
        "primary_color": "&H00FFFFFF",
        "outline_color": "&H00FF8000",    # 蓝色描边
        "back_color": "&H80000000",
        "outline": 3.5,
        "shadow": 2.0,
        "alignment": 2,
        "margin_v": 50,
        "play_res_x": 1920,
        "play_res_y": 1080,
    },
    "minimal": {
        "name": "极简半透明底",
        "font_name": "Microsoft YaHei",
        "font_size": 40,
        "primary_color": "&H00FFFFFF",
        "outline_color": "&H00000000",
        "back_color": "&HAA000000",       # 半透明黑底
        "outline": 1.0,
        "shadow": 0.5,
        "alignment": 2,
        "margin_v": 40,
        "play_res_x": 1920,
        "play_res_y": 1080,
    },
    "large": {
        "name": "大字无衬线",
        "font_name": "Arial",
        "font_size": 56,
        "primary_color": "&H00FFFFFF",
        "outline_color": "&H00000000",
        "back_color": "&H80000000",
        "outline": 3.0,
        "shadow": 2.0,
        "alignment": 2,
        "margin_v": 50,
        "play_res_x": 1920,
        "play_res_y": 1080,
    },
}


def _color_to_ass(hex_color: str) -> str:
    """
    将 #RRGGBB 或 #AARRGGBB 转为 ASS 颜色格式 &HAABBGGRR

    Args:
        hex_color: CSS 风格颜色，如 "#FFFFFF" 或 "#80FFFFFF"

    Returns:
        ASS 颜色格式
    """
    hex_color = hex_color.lstrip("#")
    if len(hex_color) == 6:
        alpha = "00"  # 不透明
        rgb = hex_color
    elif len(hex_color) == 8:
        alpha = hex_color[:2]
        rgb = hex_color[2:]
    else:
        return "&H00FFFFFF"

    # ASS 格式: &H AABBGGRR
    ass_color = f"&H{alpha}{rgb[4:6]}{rgb[2:4]}{rgb[0:2]}"
    return ass_color


def _seconds_to_ass_time(seconds: float) -> str:
    """将秒数转为 ASS 时间格式 H:MM:SS.cc（避免浮点精度丢失）"""
    # 使用 round 避免浮点精度问题：78.8 % 1 可能为 0.799999...
    total_cs = round(seconds * 100)  # 总厘秒数
    h = total_cs // 360000
    m = (total_cs % 360000) // 6000
    s = (total_cs % 6000) // 100
    cs = total_cs % 100
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _escape_ass_text(text: str) -> str:
    """转义 ASS 特殊字符"""
    # 先处理换行（ASS 用 \N 表示换行）
    text = text.replace("\n", "\\N")
    # 其他转义
    text = text.replace("{", "\\{").replace("}", "\\}")
    return text


def _build_style_line(style_config: dict) -> str:
    """
    构建 ASS Style 行

    格式: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour,
          OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut,
          ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow,
          Alignment, MarginL, MarginR, MarginV, Encoding
    """
    return (
        f"Default,"
        f"{style_config['font_name']},"
        f"{style_config['font_size']},"
        f"{style_config['primary_color']},"
        f"{style_config['primary_color']},"  # SecondaryColour
        f"{style_config['outline_color']},"
        f"{style_config['back_color']},"
        f"0,0,0,0,"                        # Bold, Italic, Underline, StrikeOut
        f"100,100,"                         # ScaleX, ScaleY
        f"0,0,"                             # Spacing, Angle
        f"1,"                               # BorderStyle (1=outline+shadow)
        f"{style_config['outline']},{style_config['shadow']},"
        f"{style_config['alignment']},"
        f"40,40,"                           # MarginL, MarginR
        f"{style_config['margin_v']},"      # MarginV
        f"1"                                # Encoding
    )


def _parse_srt_time(srt_time: str) -> float:
    """将 SRT 时间格式 HH:MM:SS,mmm 转为秒（精确值）"""
    m = re.match(r'(\d{2}):(\d{2}):(\d{2})[,.](\d{3})', srt_time)
    if not m:
        return 0.0
    # 用整数运算避免浮点精度问题
    h, mi, s, ms = int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4))
    return h * 3600 + mi * 60 + s + ms / 1000.0


def srt_to_ass(
    srt_content: str,
    style_config: dict | None = None,
    title: str = "字幕",
    progress_callback=None,
) -> str:
    """
    将 SRT 字幕转为 ASS 高级字幕

    Args:
        srt_content: SRT 格式内容
        style_config: 样式配置字典（不传则使用默认主题）
        title: 字幕标题
        progress_callback: 进度回调

    Returns:
        ASS 格式字符串
    """
    if style_config is None:
        style_config = PRESET_THEMES["default"].copy()

    # 解析 SRT 条目
    srt_entry_re = re.compile(
        r'(\d+)\s*\n'
        r'(\d{2}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*'
        r'(\d{2}:\d{2}:\d{2}[,.]\d{3})\s*\n'
        r'([\s\S]*?)(?=\n\d+\n|\Z)',
        re.MULTILINE,
    )

    entries = []
    for m in srt_entry_re.finditer(srt_content.strip() + "\n\n"):
        idx = m.group(1)
        start = m.group(2)
        end = m.group(3)
        text = m.group(4).strip()
        entries.append({"index": idx, "start": start, "end": end, "text": text})

    if not entries:
        raise ValueError("无法解析 SRT 内容，请确认格式正确")

    if progress_callback:
        progress_callback(0, "正在生成 ASS 字幕...")

    # 构建样式
    style_line = _build_style_line(style_config)

    # 构建事件
    events = []
    total = len(entries)

    for i, entry in enumerate(entries):
        start_ass = _seconds_to_ass_time(_parse_srt_time(entry["start"]))
        end_ass = _seconds_to_ass_time(_parse_srt_time(entry["end"]))
        text_ass = _escape_ass_text(entry["text"])

        events.append(
            f"Dialogue: 0,{start_ass},{end_ass},Default,,0,0,0,,{text_ass}"
        )

        if progress_callback and i % 50 == 0:
            progress_callback(int(i / total * 100), f"生成 ASS... {int(i/total*100)}%")

    # 组装完整 ASS 文件
    ass_content = ASS_HEADER_TEMPLATE.format(
        title=title,
        play_res_x=style_config.get("play_res_x", 1920),
        play_res_y=style_config.get("play_res_y", 1080),
        styles=style_line,
        events="\n".join(events),
    )

    if progress_callback:
        progress_callback(100, "ASS 字幕生成完成")

    return ass_content


def generate_ass_from_srt(
    srt_path: str | Path,
    output_dir: str | Path | None = None,
    style_config: dict | None = None,
    theme_name: str | None = None,
    progress_callback=None,
) -> Path:
    """
    从 SRT 文件生成 ASS 文件

    Args:
        srt_path: SRT 文件路径
        output_dir: 输出目录
        style_config: 自定义样式（优先级最高）
        theme_name: 预设主题名 (default/cyberpunk/anime/minimal/large)
        progress_callback: 进度回调

    Returns:
        ASS 文件路径
    """
    srt_path = Path(srt_path)

    with open(srt_path, "r", encoding="utf-8") as f:
        srt_content = f.read()

    # 确定样式
    if style_config is None:
        if theme_name and theme_name in PRESET_THEMES:
            style_config = PRESET_THEMES[theme_name].copy()
        else:
            style_config = PRESET_THEMES["default"].copy()

    title = srt_path.stem

    ass_content = srt_to_ass(
        srt_content,
        style_config=style_config,
        title=title,
        progress_callback=progress_callback,
    )

    # 确定输出路径
    if output_dir is None:
        output_dir = srt_path.parent
    else:
        output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    ass_path = output_dir / f"{title}.ass"

    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(ass_content)

    return ass_path


def get_preset_themes() -> dict:
    """获取所有预设主题"""
    return PRESET_THEMES.copy()


def create_custom_style(
    font_name: str = "Microsoft YaHei",
    font_size: int = 48,
    primary_color: str = "#FFFFFF",
    outline_color: str = "#000000",
    back_color: str = "#80000000",
    outline_width: float = 2.5,
    shadow_width: float = 1.5,
    alignment: int = 2,
    margin_v: int = 60,
    play_res_x: int = 1920,
    play_res_y: int = 1080,
) -> dict:
    """
    创建自定义样式配置

    Args:
        font_name: 字体名称
        font_size: 字体大小
        primary_color: 主文字颜色 #RRGGBB 或 #AARRGGBB
        outline_color: 描边颜色
        back_color: 背景颜色
        outline_width: 描边宽度
        shadow_width: 阴影宽度
        alignment: 对齐方式 (1-9, 数字键位置)
        margin_v: 垂直边距
        play_res_x: 播放分辨率宽
        play_res_y: 播放分辨率高

    Returns:
        样式配置字典
    """
    return {
        "font_name": font_name,
        "font_size": font_size,
        "primary_color": _color_to_ass(primary_color),
        "outline_color": _color_to_ass(outline_color),
        "back_color": _color_to_ass(back_color),
        "outline": outline_width,
        "shadow": shadow_width,
        "alignment": alignment,
        "margin_v": margin_v,
        "play_res_x": play_res_x,
        "play_res_y": play_res_y,
    }
