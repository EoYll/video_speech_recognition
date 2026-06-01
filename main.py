"""
视频语音识别 & 字幕生成工具 — 入口文件
"""
import sys
import os
import traceback
from pathlib import Path

# 确保项目根目录在 sys.path 中（兼容开发 & PyInstaller 打包）
if getattr(sys, 'frozen', False):
    PROJECT_ROOT = Path(sys.executable).parent
else:
    PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

# ── 全局崩溃日志（PyInstaller console=False 时无法看到错误） ──
CRASH_LOG = PROJECT_ROOT / "crash.log"

# ── 禁止子进程弹出控制台窗口（PyInstaller GUI 模式必需） ──
if getattr(sys, 'frozen', False) and sys.platform == 'win32':
    import subprocess as _subprocess
    _orig_popen = _subprocess.Popen
    def _no_console_popen(*args, **kwargs):
        kwargs.setdefault('startupinfo', _subprocess.STARTUPINFO(
            dwFlags=_subprocess.STARTF_USESHOWWINDOW,
            wShowWindow=0,  # SW_HIDE
        ))
        kwargs.setdefault('creationflags', 0x08000000)  # CREATE_NO_WINDOW
        return _orig_popen(*args, **kwargs)
    _subprocess.Popen = _no_console_popen

def _setup_crash_log():
    """将未捕获的异常和 stderr 写入 crash.log"""
    try:
        # 重定向 stderr 到日志文件（追加模式）
        log_file = open(CRASH_LOG, 'a', encoding='utf-8')
        sys.stderr = log_file

        # 全局异常钩子
        _original_excepthook = sys.excepthook
        def _excepthook(exc_type, exc_value, exc_tb):
            msg = ''.join(traceback.format_exception(exc_type, exc_value, exc_tb))
            try:
                with open(CRASH_LOG, 'a', encoding='utf-8') as f:
                    f.write(f"\n{'='*60}\n")
                    f.write(f"UNHANDLED EXCEPTION:\n{msg}\n")
            except Exception:
                pass
            _original_excepthook(exc_type, exc_value, exc_tb)

        sys.excepthook = _excepthook

        # 记录启动时间
        from datetime import datetime
        log_file.write(f"\n--- App started at {datetime.now().isoformat()} ---\n")
        log_file.flush()

    except Exception:
        pass  # 日志系统自身失败时不影响主程序


def main():
    """启动 GUI"""
    # PyInstaller Windows 打包必需：防止多进程无限递归生成
    import multiprocessing
    multiprocessing.freeze_support()

    # PyInstaller frozen 模式下启用崩溃日志
    if getattr(sys, 'frozen', False):
        _setup_crash_log()

    from gui.main_window import run
    run()


if __name__ == "__main__":
    main()
