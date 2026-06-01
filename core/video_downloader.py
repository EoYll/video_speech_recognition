"""
视频下载模块 — 支持 B站、YouTube 等视频平台直链解析下载
基于 yt-dlp 实现
"""
import re
import subprocess
import sys
from pathlib import Path


# 支持的平台 URL 模式
PLATFORM_PATTERNS = {
    "bilibili": [
        r"bilibili\.com/video/(BV[\w]+)",
        r"b23\.tv/([\w]+)",
    ],
    "youtube": [
        r"youtube\.com/watch\?v=([\w\-]+)",
        r"youtu\.be/([\w\-]+)",
        r"youtube\.com/shorts/([\w\-]+)",
    ],
    "douyin": [
        r"douyin\.com/video/(\d+)",
        r"v\.douyin\.com/([\w]+)",
    ],
    "generic": [
        r"https?://[^\s]+\.(mp4|avi|mkv|mov|flv|wmv|webm)(\?[^\s]*)?$",
    ],
}


def detect_platform(url: str) -> str | None:
    """
    检测 URL 对应的平台

    Args:
        url: 视频链接

    Returns:
        平台名称 (bilibili/youtube/douyin) 或 "direct" (直链) 或 None (不支持)
    """
    # 先检查是否是直链视频文件
    for pattern in PLATFORM_PATTERNS["generic"]:
        if re.search(pattern, url, re.IGNORECASE):
            return "direct"

    for platform, patterns in PLATFORM_PATTERNS.items():
        if platform == "generic":
            continue
        for pattern in patterns:
            if re.search(pattern, url, re.IGNORECASE):
                return platform

    # 通用尝试（yt-dlp 支持数百个网站）
    if url.startswith("http://") or url.startswith("https://"):
        return "unknown"  # 尝试用 yt-dlp 通用解析

    return None


def check_ytdlp_installed() -> bool:
    """检查 yt-dlp 是否已安装/可用"""
    # PyInstaller frozen 环境：yt-dlp 已打包在内，直接验证导入
    if getattr(sys, 'frozen', False):
        try:
            import yt_dlp
            return True
        except ImportError:
            return False

    # 开发环境：通过子进程检查
    try:
        result = subprocess.run(
            [sys.executable, "-m", "yt_dlp", "--version"],
            capture_output=True, text=True, timeout=10,
        )
        return result.returncode == 0
    except Exception:
        # 回退：尝试直接导入
        try:
            import yt_dlp
            return True
        except ImportError:
            return False


def install_ytdlp(progress_callback=None) -> bool:
    """
    安装 yt-dlp（仅在开发环境可用）

    Args:
        progress_callback: 进度回调

    Returns:
        安装是否成功
    """
    # PyInstaller frozen 环境：yt-dlp 已打包，无需安装
    if getattr(sys, 'frozen', False):
        if progress_callback:
            progress_callback(100, "yt-dlp 已内置，无需安装")
        return True

    if progress_callback:
        progress_callback(0, "正在安装 yt-dlp（首次使用需要下载）...")

    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "yt-dlp"],
            capture_output=True, text=True, timeout=120,
        )
        if result.returncode != 0:
            if progress_callback:
                progress_callback(0, f"安装失败: {result.stderr[:200]}")
            return False
        return True
    except Exception as e:
        if progress_callback:
            progress_callback(0, f"安装异常: {str(e)[:200]}")
        return False


def download_video(
    url: str,
    output_dir: str | Path,
    progress_callback=None,
    format_filter: str = "best[height<=1080]/best",
) -> dict:
    """
    下载视频

    Args:
        url: 视频 URL
        output_dir: 输出目录
        progress_callback: 进度回调 callback(pct: int, msg: str)
        format_filter: 格式过滤条件

    Returns:
        {
            "success": bool,
            "file_path": str | None,   # 下载的文件路径
            "title": str,
            "platform": str,
            "error": str | None,
        }
    """
    import yt_dlp

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    result = {
        "success": False,
        "file_path": None,
        "title": "",
        "platform": detect_platform(url) or "unknown",
        "error": None,
    }

    def _progress_hook(d):
        """yt-dlp 进度钩子"""
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            downloaded = d.get("downloaded_bytes", 0)
            if total > 0 and progress_callback:
                pct = int(downloaded / total * 100)
                speed = d.get("speed", 0)
                if speed:
                    speed_str = _format_speed(speed)
                    progress_callback(pct, f"下载中... {pct}% ({speed_str})")
                else:
                    progress_callback(pct, f"下载中... {pct}%")
        elif d["status"] == "finished" and progress_callback:
            progress_callback(95, "下载完成，正在处理...")

    def _progress_hook_post(d):
        if d["status"] == "finished":
            result["file_path"] = d.get("filepath", "")
            result["title"] = d.get("info_dict", {}).get("title", "")

    # yt-dlp 配置
    # 针对不同平台使用不同的默认格式策略
    platform = detect_platform(url) or "unknown"
    actual_format = _get_format_for_platform(platform, format_filter)

    ydl_opts = {
        "format": actual_format,
        "outtmpl": str(output_dir / "%(title).100s.%(ext)s"),
        "progress_hooks": [_progress_hook],
        "postprocessor_hooks": [_progress_hook_post],
        "quiet": True,
        "no_warnings": True,
        "merge_output_format": "mp4",
        # 针对 B站 不使用 cookies，但允许访问
        "extractor_args": {
            "bilibili": {"skip": ["danmaku"]},
        },
        # 允许不完整/失败格式时自动尝试备选
        "ignore_no_formats_error": True,
    }

    try:
        if progress_callback:
            progress_callback(0, f"正在解析视频链接...")

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            result["title"] = info.get("title", "未知标题")

            if not result["file_path"]:
                ext = info.get("ext", "mp4")
                result["file_path"] = str(
                    output_dir / f"{info.get('title', 'video')[:100]}.{ext}"
                )

            if result["file_path"] and Path(result["file_path"]).exists():
                result["success"] = True
            elif result["file_path"]:
                possible_files = sorted(
                    output_dir.glob(f"*{Path(result['file_path']).suffix}"),
                    key=lambda p: p.stat().st_mtime, reverse=True,
                )
                if possible_files:
                    result["file_path"] = str(possible_files[0])
                    result["success"] = True
                else:
                    result["error"] = "下载的文件未找到"
            else:
                result["error"] = "下载完成但未能定位文件"

        if progress_callback:
            progress_callback(100, "视频下载完成")

        return result

    except Exception as e:
        error_str = str(e)

        # 格式不可用时自动回退为 best
        if "Requested format is not available" in error_str and actual_format != "best":
            if progress_callback:
                progress_callback(0, f"指定格式不可用，尝试最佳可用格式...")
            try:
                ydl_opts["format"] = "best"
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=True)
                    result["title"] = info.get("title", "未知标题")
                    if not result["file_path"]:
                        ext = info.get("ext", "mp4")
                        result["file_path"] = str(
                            output_dir / f"{info.get('title', 'video')[:100]}.{ext}"
                        )
                    if result["file_path"] and Path(result["file_path"]).exists():
                        result["success"] = True
                    elif result["file_path"]:
                        possible_files = sorted(
                            output_dir.glob(f"*{Path(result['file_path']).suffix}"),
                            key=lambda p: p.stat().st_mtime, reverse=True,
                        )
                        if possible_files:
                            result["file_path"] = str(possible_files[0])
                            result["success"] = True
                        else:
                            result["error"] = "下载的文件未找到"

                if result["success"] and progress_callback:
                    progress_callback(100, "视频下载完成（使用最佳可用格式）")
                return result
            except Exception as fallback_error:
                error_str = str(fallback_error)
        # 简化常见错误信息
        if "HTTP Error 403" in error_str:
            error_str = "视频被屏蔽或需要登录 (HTTP 403)"
        elif "Video unavailable" in error_str:
            error_str = "视频不可用，可能已被删除或设为私有"
        elif "This video is private" in error_str:
            error_str = "该视频为私有视频，无法下载"
        elif "Sign in" in error_str:
            error_str = "该视频需要登录才能访问"

        result["error"] = error_str
        return result


def _get_format_for_platform(platform: str, user_format: str) -> str:
    """
    根据平台返回合适的下载格式

    B站需要特殊的格式选择器，通用的 best[height<=X] 不适用。
    """
    # 如果用户已选了具体的格式（如仅音频），直接使用
    if user_format in ("bestaudio/best", "best"):
        return user_format

    # 平台专用格式
    platform_formats = {
        "bilibili": {
            "best[height<=1080]/best": "bv[height<=1080]+ba/b[height<=1080]/best",
            "best[height<=720]/best": "bv[height<=720]+ba/b[height<=720]/best",
            "best[height<=480]/best": "bv[height<=480]+ba/b[height<=480]/best",
            "best": "bv+ba/best",
        },
        "youtube": {
            "best[height<=1080]/best": "bestvideo[height<=1080]+bestaudio/best[height<=1080]/best",
        },
        "douyin": {
            "best[height<=1080]/best": "best[height<=1080]/best",
        },
    }

    if platform in platform_formats:
        return platform_formats[platform].get(user_format, user_format)

    return user_format


def _format_speed(speed_bytes: float) -> str:
    """格式化下载速度"""
    if speed_bytes > 1024 * 1024:
        return f"{speed_bytes / (1024 * 1024):.1f} MB/s"
    elif speed_bytes > 1024:
        return f"{speed_bytes / 1024:.0f} KB/s"
    else:
        return f"{speed_bytes:.0f} B/s"


def extract_video_info(url: str) -> dict | None:
    """
    获取视频信息（不下载）

    Args:
        url: 视频 URL

    Returns:
        {"title": str, "duration": int, "uploader": str, ...} 或 None
    """
    import yt_dlp

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            return {
                "title": info.get("title", ""),
                "duration": info.get("duration", 0),
                "uploader": info.get("uploader", ""),
                "description": (info.get("description") or "")[:500],
                "thumbnail": info.get("thumbnail", ""),
                "platform": detect_platform(url) or info.get("extractor", "unknown"),
            }
    except Exception:
        return None
