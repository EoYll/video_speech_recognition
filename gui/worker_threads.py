"""
后台工作线程 — 将所有耗时操作放入 QThread，避免阻塞 UI
"""
from pathlib import Path
from PyQt6.QtCore import QThread, pyqtSignal


class ModelLoadWorker(QThread):
    """
    后台加载 Whisper 模型，避免启动时卡 UI
    """

    progress = pyqtSignal(str)       # 状态消息
    finished = pyqtSignal(object, str, str)  # (model, device_type, device_name)
    error = pyqtSignal(str)

    def __init__(self, model_size: str):
        super().__init__()
        self.model_size = model_size

    def run(self):
        try:
            from core.speech_recognizer import load_model

            def cb(msg):
                self.progress.emit(msg)

            model, device, device_name = load_model(self.model_size, progress_callback=cb)
            self.finished.emit(model, device, device_name)
        except Exception as e:
            import traceback
            self.error.emit(f"模型加载失败:\n{str(e)}\n{traceback.format_exc()}")


class SummaryWorker(QThread):
    """
    仅执行 LLM 总结（不重新识别），用于已识别视频补充总结
    """

    progress = pyqtSignal(int, str)
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, full_text: str, timeline_text: str):
        super().__init__()
        self.full_text = full_text
        self.timeline_text = timeline_text

    def run(self):
        try:
            from core.summarizer import summarize_all

            self.progress.emit(0, "正在生成整体概括...")
            summaries = summarize_all(
                self.full_text,
                self.timeline_text,
                progress_callback=lambda pct, msg: self.progress.emit(pct, msg),
            )
            self.progress.emit(100, "[OK] 总结生成完成")
            self.finished.emit(summaries)
        except Exception as e:
            import traceback
            self.error.emit(f"总结生成失败:\n{str(e)}\n{traceback.format_exc()}")


class ProcessWorker(QThread):
    """
    视频处理工作线程
    流程: 提取音频 → 语音识别 → 生成字幕 → (可选)LLM总结
    """

    progress = pyqtSignal(int, str)
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(
        self,
        video_path: str,
        output_dir: str,
        whisper_model,
        do_summarize: bool = True,
        language: str | None = None,
    ):
        super().__init__()
        self.video_path = video_path
        self.output_dir = output_dir
        self.whisper_model = whisper_model
        self.do_summarize = do_summarize
        self.language = language

    def run(self):
        try:
            from core import (
                extract_audio,
                transcribe_audio,
                generate_srt,
                generate_full_text,
                generate_timeline_text,
            )
            from core.speech_recognizer import get_audio_duration

            video_path = Path(self.video_path)
            audio_exts = {".mp3", ".wav", ".m4a", ".flac", ".ogg", ".wma", ".aac"}

            # 第一步：提取音频（如果是视频）或直接用音频文件 (0-15%)
            if video_path.suffix.lower() in audio_exts:
                # 直接使用音频文件，跳过提取
                self.progress.emit(5, f"检测到音频文件，跳过提取: {video_path.name}")
                audio_path = video_path
            else:
                self.progress.emit(0, "正在提取音频...")
                audio_path = extract_audio(self.video_path, self.output_dir)
                self.progress.emit(15, "音频提取完成，准备语音识别...")

            # 获取音频时长用于进度展示
            duration = get_audio_duration(audio_path)

            # 第二步：语音识别 (15-90%)  — 这是最耗时的阶段
            if duration > 0:
                mins = int(duration // 60)
                secs = int(duration % 60)
                dur_str = f"{mins}分{secs}秒" if mins > 0 else f"{secs}秒"
                est_time = "约需 1-3 倍音频时长"
            else:
                dur_str = "未知时长"
                est_time = "请耐心等待"

            self.progress.emit(15, f"正在进行语音识别（{dur_str}，{est_time}）...")

            def transcribe_progress(pct, msg):
                # Whisper 内部进度映射到 15-90 区间
                mapped = 15 + int(pct * 0.75)
                self.progress.emit(mapped, msg)

            result = transcribe_audio(
                audio_path,
                model=self.whisper_model,
                language=self.language,
                progress_callback=transcribe_progress,
            )

            # 第三步：生成字幕 (90-95%)
            self.progress.emit(90, "正在生成字幕文件...")
            video_stem = Path(self.video_path).stem
            srt_path = generate_srt(result, self.output_dir, video_stem)

            # 自动生成 ASS 字幕（带黑边描边，解决白字看不清的问题）
            self.progress.emit(92, "正在生成 ASS 样式字幕（白字黑边）...")
            ass_path = None
            try:
                from core.subtitle_styler import generate_ass_from_srt
                ass_path = generate_ass_from_srt(
                    srt_path,
                    output_dir=self.output_dir,
                    theme_name="default",  # 默认白字黑边主题
                )
            except Exception as e:
                import traceback
                print(f"[WARN] ASS 字幕生成失败: {e}\n{traceback.format_exc()}")

            full_text = generate_full_text(result)
            timeline_text = generate_timeline_text(result)

            output = {
                "success": True,
                "video_name": Path(self.video_path).name,
                "video_stem": video_stem,
                "srt_path": str(srt_path),
                "ass_path": str(ass_path) if ass_path else None,
                "full_text": full_text,
                "timeline_text": timeline_text,
                "language": result.get("language", "unknown"),
                "duration": result["segments"][-1]["end"] if result["segments"] else 0,
                "segments_count": len(result["segments"]),
                "summaries": None,
            }

            # 第四步：LLM 总结 (95-100%)
            if self.do_summarize:
                self.progress.emit(95, "正在调用大模型生成总结...")

                def summary_progress(pct, msg):
                    mapped = 95 + int(pct * 0.05)
                    self.progress.emit(mapped, msg)

                from core.summarizer import summarize_all
                summaries = summarize_all(
                    full_text,
                    timeline_text,
                    progress_callback=summary_progress,
                )
                output["summaries"] = summaries

            self.progress.emit(100, "处理完成")
            self.finished.emit(output)

            # 清理临时音频文件（保留原始文件和字幕）
            try:
                # 只有从视频提取的临时音频才删除
                if audio_path != video_path:
                    audio_path.unlink(missing_ok=True)
            except Exception:
                pass

        except Exception as e:
            import traceback
            self.error.emit(f"{str(e)}\n{traceback.format_exc()}")


# ====== 新增 Worker ======

class TranslateWorker(QThread):
    """字幕翻译工作线程"""

    progress = pyqtSignal(int, str)
    finished = pyqtSignal(str)       # 输出文件路径
    error = pyqtSignal(str)

    def __init__(self, srt_path: str, target_lang: str, output_dir: str,
                 bilingual: bool = True, source_lang: str | None = None):
        super().__init__()
        self.srt_path = srt_path
        self.target_lang = target_lang
        self.output_dir = output_dir
        self.bilingual = bilingual
        self.source_lang = source_lang

    def run(self):
        try:
            from core.translator import translate_srt_file

            def progress_cb(pct, msg):
                self.progress.emit(pct, msg)

            output_path = translate_srt_file(
                self.srt_path,
                target_lang=self.target_lang,
                output_dir=self.output_dir,
                bilingual=self.bilingual,
                source_lang=self.source_lang,
                progress_callback=progress_cb,
            )
            self.progress.emit(100, f"翻译字幕已保存: {Path(output_path).name}")
            self.finished.emit(str(output_path))
        except Exception as e:
            import traceback
            self.error.emit(f"字幕翻译失败:\n{str(e)}\n{traceback.format_exc()}")


class DownloadWorker(QThread):
    """视频下载工作线程"""

    progress = pyqtSignal(int, str)
    finished = pyqtSignal(dict)      # {success, file_path, title, platform, error}
    error = pyqtSignal(str)

    def __init__(self, url: str, output_dir: str):
        super().__init__()
        self.url = url
        self.output_dir = output_dir

    def run(self):
        try:
            from core.video_downloader import download_video, check_ytdlp_installed, install_ytdlp

            # 检查 yt-dlp 是否安装
            if not check_ytdlp_installed():
                self.progress.emit(0, "首次使用，正在安装依赖 (yt-dlp)...")
                ok = install_ytdlp(progress_callback=lambda pct, msg: self.progress.emit(pct, msg))
                if not ok:
                    self.error.emit("yt-dlp 安装失败，请手动执行: pip install yt-dlp")
                    return

            def progress_cb(pct, msg):
                self.progress.emit(pct, msg)

            result = download_video(
                self.url,
                self.output_dir,
                progress_callback=progress_cb,
            )

            if result["success"]:
                self.progress.emit(100, f"下载完成: {result.get('title', '')}")
                self.finished.emit(result)
            else:
                self.error.emit(result.get("error", "下载失败: 未知错误"))

        except BaseException as e:
            import traceback
            msg = f"视频下载失败:\n{str(e)}\n{traceback.format_exc()}"
            # 写入崩溃日志
            try:
                import sys as _sys
                from pathlib import Path
                if getattr(_sys, 'frozen', False):
                    log_path = Path(_sys.executable).parent / "crash.log"
                    with open(log_path, 'a', encoding='utf-8') as f:
                        f.write(f"\n{'='*60}\nDownloadWorker CRASH:\n{msg}\n")
            except Exception:
                pass
            self.error.emit(msg)


class SubtitleStyleWorker(QThread):
    """字幕样式转换工作线程"""

    progress = pyqtSignal(int, str)
    finished = pyqtSignal(str)       # 输出文件路径
    error = pyqtSignal(str)

    def __init__(self, srt_path: str, output_dir: str, style_config: dict):
        super().__init__()
        self.srt_path = srt_path
        self.output_dir = output_dir
        self.style_config = style_config

    def run(self):
        try:
            from core.subtitle_styler import generate_ass_from_srt

            def progress_cb(pct, msg):
                self.progress.emit(pct, msg)

            ass_path = generate_ass_from_srt(
                self.srt_path,
                output_dir=self.output_dir,
                style_config=self.style_config,
                progress_callback=progress_cb,
            )
            self.progress.emit(100, f"ASS 字幕已生成: {Path(ass_path).name}")
            self.finished.emit(str(ass_path))
        except Exception as e:
            import traceback
            self.error.emit(f"字幕样式转换失败:\n{str(e)}\n{traceback.format_exc()}")


class VideoInfoWorker(QThread):
    """获取视频信息工作线程（不下载）"""

    finished = pyqtSignal(dict)       # 视频信息字典
    error = pyqtSignal(str)

    def __init__(self, url: str):
        super().__init__()
        self.url = url

    def run(self):
        try:
            from core.video_downloader import extract_video_info, check_ytdlp_installed, install_ytdlp

            if not check_ytdlp_installed():
                ok = install_ytdlp()
                if not ok:
                    self.error.emit("依赖安装失败")
                    return

            info = extract_video_info(self.url)
            if info:
                self.finished.emit(info)
            else:
                self.error.emit("无法获取视频信息，请检查链接是否有效")
        except BaseException as e:
            import traceback
            msg = f"获取视频信息失败:\n{str(e)}\n{traceback.format_exc()}"
            # 写入崩溃日志
            try:
                import sys
                from pathlib import Path
                if getattr(sys, 'frozen', False):
                    log_path = Path(sys.executable).parent / "crash.log"
                    with open(log_path, 'a', encoding='utf-8') as f:
                        f.write(f"\n{'='*60}\nVideoInfoWorker CRASH:\n{msg}\n")
            except Exception:
                pass
            self.error.emit(msg)
