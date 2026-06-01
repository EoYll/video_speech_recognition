"""
字幕翻译模块 — 使用 LLM 将 SRT 字幕翻译为多语言
支持双语字幕和纯翻译字幕
"""
import re
from pathlib import Path
from openai import OpenAI
from config import load_config

# 支持的目标语言
SUPPORTED_LANGUAGES = {
    "en": "English",
    "zh": "中文",
    "ja": "日本語",
    "ko": "한국어",
    "fr": "Français",
    "de": "Deutsch",
    "es": "Español",
    "pt": "Português",
    "ru": "Русский",
    "th": "ไทย",
    "vi": "Tiếng Việt",
    "ar": "العربية",
}

# 语言名称映射（Whisper 返回的代码 → 显示名）
_LANG_DISPLAY = {
    "zh": "中文", "en": "English", "ja": "日本語", "ko": "한국어",
    "fr": "Français", "de": "Deutsch", "es": "Español", "pt": "Português",
    "ru": "Русский", "th": "ไทย", "vi": "Tiếng Việt", "ar": "العربية",
}

# CJK Unicode 范围
_CJK_RE = re.compile(r'[\u4e00-\u9fff\u3040-\u309f\u30a0-\u30ff\uac00-\ud7af]')


def detect_source_language(texts: list[str]) -> str:
    """
    从文本内容推断源语言

    对前 20 条文本抽样分析 CJK 字符占比：
    > 30% CJK → 进一步区分中/日/韩
    否则 → 英文（拉丁语系）

    Returns:
        语言代码: "zh" / "en" / "ja" / "ko"
    """
    sample = " ".join(texts[:min(20, len(texts))])
    if not sample.strip():
        return "zh"

    cjk_chars = len(_CJK_RE.findall(sample))
    total_chars = len(sample.replace(" ", "").replace("\n", "")) + 1
    cjk_ratio = cjk_chars / total_chars

    if cjk_ratio > 0.3:
        # 进一步区分中日韩
        hiragana = len(re.findall(r'[\u3040-\u309f]', sample))
        hangul = len(re.findall(r'[\uac00-\ud7af]', sample))
        if hiragana > hangul and hiragana > 0:
            return "ja"
        elif hangul > hiragana and hangul > 0:
            return "ko"
        return "zh"
    return "en"

# SRT 条目解析正则
_SRT_ENTRY = re.compile(
    r'(\d+)\s*\n'
    r'(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*'
    r'(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*\n'
    r'([\s\S]*?)(?=\n\d+\n|\Z)'
)


def _get_client() -> OpenAI:
    """获取 OpenAI 客户端"""
    config = load_config()
    llm_config = config["llm"]
    if not llm_config.get("api_key"):
        raise ValueError("请先在设置中配置 LLM API Key")
    return OpenAI(
        api_key=llm_config["api_key"],
        base_url=llm_config["base_url"],
    )


def parse_srt_entries(srt_content: str) -> list[dict]:
    """
    解析 SRT 内容为条目列表

    Returns:
        [{"index": 1, "start": "00:00:01,000", "end": "00:00:03,000", "text": "..."}, ...]
    """
    entries = []
    for m in _SRT_ENTRY.finditer(srt_content.strip() + "\n\n"):
        index = int(m.group(1))
        start = f"{m.group(2)}:{m.group(3)}:{m.group(4)},{m.group(5)}"
        end = f"{m.group(6)}:{m.group(7)}:{m.group(8)},{m.group(9)}"
        text = m.group(10).strip()
        entries.append({"index": index, "start": start, "end": end, "text": text})
    return entries


def translate_batch(
    texts: list[str],
    target_lang: str,
    source_lang: str = "zh",
    progress_callback=None,
) -> list[str]:
    """
    批量翻译字幕文本

    Args:
        texts: 待翻译文本列表
        target_lang: 目标语言代码 (en/ja/ko/...)
        source_lang: 源语言代码
        progress_callback: 进度回调 callback(pct: int, msg: str)

    Returns:
        翻译后的文本列表
    """
    config = load_config()
    llm_config = config["llm"]
    client = _get_client()

    target_name = SUPPORTED_LANGUAGES.get(target_lang, target_lang)
    source_name = _LANG_DISPLAY.get(source_lang, source_lang)

    # 同语言无需翻译
    if source_lang == target_lang:
        if progress_callback:
            progress_callback(100, f"源=目标 ({source_name})，跳过翻译")
        return list(texts)

    # 分批处理，每批最多 20 条
    batch_size = 20
    all_translated = []

    total_batches = (len(texts) + batch_size - 1) // batch_size

    for batch_idx in range(0, len(texts), batch_size):
        batch = texts[batch_idx:batch_idx + batch_size]
        batch_num = batch_idx // batch_size + 1

        if progress_callback:
            pct = int(batch_num / total_batches * 100)
            progress_callback(pct, f"翻译中 ({source_name}→{target_name}) {batch_num}/{total_batches}")

        # 构建翻译请求
        numbered = "\n".join(
            f"[{i}] {text}"
            for i, text in enumerate(batch)
        )

        system_prompt = f"""你是一个专业的字幕翻译助手。
请将以下 {source_name} 字幕翻译成 {target_name}。
规则：
1. 保持每行的编号 [N] 格式不变
2. 翻译要自然流畅、口语化
3. 保持原文的语气和风格
4. 每行翻译尽量简洁，适合字幕显示
5. 只返回翻译结果，不要添加任何解释"""

        try:
            response = client.chat.completions.create(
                model=llm_config["model"],
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": numbered},
                ],
                temperature=0.3,
                max_tokens=4096,
                timeout=120,
            )
            result = response.choices[0].message.content.strip()

            # 解析返回的编号行
            translated_batch = _parse_numbered_result(result, len(batch))
            all_translated.extend(translated_batch)

        except Exception as e:
            # 单批失败时，用原文填充
            print(f"[WARN] 翻译批次 {batch_num} 失败: {e}")
            all_translated.extend(batch)

    if progress_callback:
        progress_callback(100, "翻译完成")

    return all_translated


def _parse_numbered_result(text: str, expected_count: int) -> list[str]:
    """解析 LLM 返回的编号翻译结果"""
    lines = text.strip().split("\n")
    results = [""] * expected_count

    for line in lines:
        m = re.match(r'\[(\d+)\]\s*(.*)', line.strip())
        if m:
            idx = int(m.group(1))
            content = m.group(2).strip()
            if 0 <= idx < expected_count:
                results[idx] = content

    # 填充未能解析的行（保留原文）
    for i in range(expected_count):
        if not results[i]:
            results[i] = f"[未翻译]"

    return results


def translate_srt(
    srt_content: str,
    target_lang: str,
    output_path: str | Path,
    bilingual: bool = False,
    source_lang: str | None = None,
    progress_callback=None,
) -> Path:
    """
    翻译 SRT 字幕文件

    Args:
        srt_content: 原始 SRT 内容
        target_lang: 目标语言代码
        output_path: 输出文件路径
        bilingual: 是否生成双语字幕（原文在上，翻译在下）
        source_lang: 源语言代码（None 则自动检测；与 target 相同时跳过翻译）
        progress_callback: 进度回调

    Returns:
        输出文件路径
    """
    entries = parse_srt_entries(srt_content)

    if not entries:
        raise ValueError("SRT 文件中没有找到有效的字幕条目")

    # 提取文本
    texts = [e["text"] for e in entries]

    # 自动检测源语言（如果未提供）
    if source_lang is None:
        source_lang = detect_source_language(texts)

    source_name = _LANG_DISPLAY.get(source_lang, source_lang)
    target_name = SUPPORTED_LANGUAGES.get(target_lang, target_lang)

    # 批量翻译
    if progress_callback:
        progress_callback(0, f"翻译: {source_name} → {target_name} ...")

    translated = translate_batch(
        texts,
        target_lang=target_lang,
        source_lang=source_lang,
        progress_callback=progress_callback,
    )

    # 生成翻译后的 SRT
    if progress_callback:
        progress_callback(95, "正在生成翻译字幕文件...")

    output_lines = []
    for entry, trans_text in zip(entries, translated):
        output_lines.append(str(entry["index"]))
        output_lines.append(f"{entry['start']} --> {entry['end']}")

        if bilingual:
            output_lines.append(entry["text"])
            output_lines.append(trans_text)
        else:
            output_lines.append(trans_text)

        output_lines.append("")  # 空行

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(output_lines))

    if progress_callback:
        progress_callback(100, f"翻译字幕已保存: {output_path.name}")

    return output_path


def translate_srt_file(
    srt_path: str | Path,
    target_lang: str,
    output_dir: str | Path | None = None,
    bilingual: bool = False,
    source_lang: str | None = None,
    progress_callback=None,
) -> Path:
    """
    翻译 SRT 字幕文件（文件级别接口）

    Args:
        srt_path: SRT 文件路径
        target_lang: 目标语言代码
        output_dir: 输出目录（默认与源文件同目录）
        bilingual: 是否双语字幕
        source_lang: 源语言代码（None 则自动检测）
        progress_callback: 进度回调

    Returns:
        输出文件路径
    """
    srt_path = Path(srt_path)

    with open(srt_path, "r", encoding="utf-8") as f:
        srt_content = f.read()

    if output_dir is None:
        output_dir = srt_path.parent
    else:
        output_dir = Path(output_dir)

    lang_suffix = f".{target_lang}"
    if bilingual:
        lang_suffix += ".bilingual"

    output_name = f"{srt_path.stem}{lang_suffix}.srt"
    output_path = output_dir / output_name

    return translate_srt(
        srt_content,
        target_lang=target_lang,
        output_path=output_path,
        bilingual=bilingual,
        source_lang=source_lang,
        progress_callback=progress_callback,
    )
