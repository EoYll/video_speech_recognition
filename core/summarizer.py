"""
LLM 总结模块 — 调用大模型对视频内容进行总结
支持 OpenAI 兼容接口（OpenAI / 阿里百炼 / DeepSeek 等）
"""
from openai import OpenAI
from config import load_config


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


def _call_llm(
    system_prompt: str,
    user_content: str,
    progress_callback=None,
) -> str:
    """
    调用 LLM API

    Args:
        system_prompt: 系统提示词
        user_content: 用户内容
        progress_callback: 进度回调

    Returns:
        LLM 响应文本
    """
    config = load_config()
    llm_config = config["llm"]

    if progress_callback:
        progress_callback(0, "正在调用大模型生成总结...")

    client = _get_client()

    response = client.chat.completions.create(
        model=llm_config["model"],
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
        temperature=0.5,
        max_tokens=4096,
        timeout=60,  # 60 秒超时，防止 API 卡死
    )

    if progress_callback:
        progress_callback(100, "总结完成")

    return response.choices[0].message.content.strip()


def summarize_overall(
    full_text: str,
    progress_callback=None,
) -> str:
    """
    整体概括 — 用一段话总结视频内容

    Args:
        full_text: 视频转写完整文本
        progress_callback: 进度回调

    Returns:
        整体概括文本
    """
    system_prompt = """你是一个专业的视频内容总结助手。请根据以下视频的语音转写内容，
用一段简洁清晰的话（200-400字）概括整个视频的主要内容。要求：
1. 语言流畅自然
2. 突出重点信息
3. 使用中文输出"""

    return _call_llm(system_prompt, full_text, progress_callback)


def summarize_key_points(
    full_text: str,
    progress_callback=None,
) -> str:
    """
    要点提炼 — 提取核心要点

    Args:
        full_text: 视频转写完整文本
        progress_callback: 进度回调

    Returns:
        Markdown 格式的要点列表
    """
    system_prompt = """你是一个专业的视频内容总结助手。请根据以下视频的语音转写内容，
提炼出核心要点，以 bullet points 形式呈现。要求：
1. 每个要点简洁明了（一句话）
2. 按重要性排序
3. 提炼 5-10 个要点
4. 使用中文输出
5. 使用 Markdown 的 - 列表格式"""

    return _call_llm(system_prompt, full_text, progress_callback)


def summarize_by_segments(
    timeline_text: str,
    progress_callback=None,
) -> str:
    """
    分段摘要 — 按时间段分段总结

    Args:
        timeline_text: 带时间轴的转写文本
        progress_callback: 进度回调

    Returns:
        分段摘要文本
    """
    system_prompt = """你是一个专业的视频内容总结助手。请根据以下带有时间戳的视频转写内容，
按逻辑段落分段总结。要求：
1. 将内容按主题分为 3-6 个段落
2. 每个段落标明大概的时间范围
3. 每段用 1-2 句话概括该段的主题
4. 使用中文输出
5. 格式示例:
   📍 [00:00 - 05:30] 开场介绍：...
   📍 [05:30 - 12:00] 核心内容：..."""

    return _call_llm(system_prompt, timeline_text, progress_callback)


def summarize_all(
    full_text: str,
    timeline_text: str,
    progress_callback=None,
) -> dict:
    """
    生成所有类型的总结

    Args:
        full_text: 完整文本
        timeline_text: 带时间轴文本
        progress_callback: 进度回调

    Returns:
        {
            "overall": str,      # 整体概括
            "key_points": str,   # 要点提炼
            "segments": str,     # 分段摘要
        }
    """
    if progress_callback:
        progress_callback(0, "正在生成整体概括...")

    overall = summarize_overall(full_text)

    if progress_callback:
        progress_callback(33, "正在提炼核心要点...")

    key_points = summarize_key_points(full_text)

    if progress_callback:
        progress_callback(66, "正在生成分段摘要...")

    segments = summarize_by_segments(timeline_text)

    if progress_callback:
        progress_callback(100, "全部总结完成")

    return {
        "overall": overall,
        "key_points": key_points,
        "segments": segments,
    }
