"""
一键打包脚本（onedir 文件夹模式 — 启动快，无需解压）

用法:
  python build.py                 GPU 版（默认，体积大，支持 CUDA 加速）
  python build.py --cpu           CPU 版（体积小，无需 NVIDIA 显卡）
  python build.py --cpu --debug   CPU 调试版（显示控制台，可看到错误信息）

输出:
  GPU 版: dist/视频语音识别工具/
  CPU 版: dist/视频语音识别工具_CPU/
"""
import os
import sys
import shutil
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent

# ── 解析命令行参数 ─────────────────────────────────────────
CPU_MODE = "--cpu" in sys.argv
DEBUG_MODE = "--debug" in sys.argv

if CPU_MODE:
    SPEC_FILE = PROJECT_ROOT / "build_cpu.spec"
    DIST_NAME = "视频语音识别工具_CPU"
    MODE_LABEL = "CPU"
else:
    SPEC_FILE = PROJECT_ROOT / "build.spec"
    DIST_NAME = "视频语音识别工具"
    MODE_LABEL = "GPU"

if DEBUG_MODE:
    DIST_NAME = DIST_NAME + "_Debug"
    MODE_LABEL = MODE_LABEL + " 调试版"

DIST_DIR = PROJECT_ROOT / "dist" / DIST_NAME
DIST_EXE = DIST_DIR / f"{DIST_NAME}.exe"


def step(msg: str):
    """打印步骤"""
    print(f"\n{'='*60}")
    print(f"  {msg}")
    print(f"{'='*60}")


def find_ffmpeg() -> Path | None:
    """查找 FFmpeg 可执行文件"""
    # 1. 从 imageio_ffmpeg 包中查找
    try:
        import imageio_ffmpeg
        ffmpeg_path = Path(imageio_ffmpeg.get_ffmpeg_exe())
        if ffmpeg_path.exists():
            return ffmpeg_path
    except Exception:
        pass

    # 2. 从 PATH 中查找
    ffmpeg_in_path = shutil.which("ffmpeg")
    if ffmpeg_in_path:
        return Path(ffmpeg_in_path)

    return None


def get_dir_size_mb(path: Path) -> float:
    """计算目录总大小（MB）"""
    total = 0
    for f in path.rglob("*"):
        if f.is_file():
            total += f.stat().st_size
    return total / (1024 * 1024)


def build():
    """主构建流程"""

    # ── 1. 清理旧构建 ──
    step("1/6 清理旧构建...")
    for d in ["build", "dist"]:
        p = PROJECT_ROOT / d
        if p.exists():
            try:
                shutil.rmtree(p)
                print(f"  [OK] 已删除 {d}/")
            except PermissionError:
                print(f"  [WARN] {d}/ 被占用，跳过清理（可能影响构建）")
    for pycache in PROJECT_ROOT.rglob("__pycache__"):
        shutil.rmtree(pycache, ignore_errors=True)

    # ── 2. PyInstaller 打包 ──
    step(f"2/6 PyInstaller 打包中 [{MODE_LABEL}] (请耐心等待，约 3-8 分钟)...")
    if DEBUG_MODE:
        print(f"  [DEBUG] 调试模式：控制台已启用，可查看运行时错误")
        print(f"  [DEBUG] 启动后请从命令行运行 exe 以查看错误输出")
        # 调试模式：读取 spec 文件并临时修改 console=True
        spec_content = SPEC_FILE.read_text(encoding="utf-8")
        spec_content = spec_content.replace("console=False", "console=True")
        SPEC_FILE.write_text(spec_content, encoding="utf-8")

    result = subprocess.run(
        [
            sys.executable, "-m", "PyInstaller",
            "--clean",
            "--noconfirm",
            str(SPEC_FILE),
        ],
        cwd=str(PROJECT_ROOT),
        capture_output=False,
    )

    if DEBUG_MODE:
        # 恢复 spec 文件
        spec_content = SPEC_FILE.read_text(encoding="utf-8")
        spec_content = spec_content.replace("console=True", "console=False")
        SPEC_FILE.write_text(spec_content, encoding="utf-8")
    if result.returncode != 0:
        print("\n[ERROR] PyInstaller 打包失败！请检查上方错误信息")
        return

    # ── 3. 验证输出 ──
    step("3/6 验证输出...")
    if not DIST_EXE.exists():
        print(f"  [ERROR] 输出未找到: {DIST_EXE}")
        return
    print(f"  [OK] EXE 已生成: {DIST_EXE.name}")

    # ── 4. 复制 FFmpeg ──
    step("4/6 复制 FFmpeg...")
    ffmpeg_path = find_ffmpeg()
    if ffmpeg_path:
        dest = DIST_DIR / "ffmpeg.exe"
        shutil.copy2(ffmpeg_path, dest)
        print(f"  [OK] FFmpeg: {ffmpeg_path.name} -> {dest.name}")
    else:
        print("  [WARN] 未找到 FFmpeg（视频处理可能受影响）")

    # ── 5. 创建启动脚本 ──
    step("5/6 创建启动脚本...")
    bat_content = f"""@echo off
chcp 65001 >nul
title 视频语音识别工具 ({MODE_LABEL}版)
echo.
echo   ╔════════════════════════════════════╗
echo   ║   视频语音识别与字幕生成工具     ║
echo   ║         ({MODE_LABEL} 版)              ║
echo   ╚════════════════════════════════════╝
echo.
set "PATH=%~dp0;%PATH%"
if exist "%~dp0ffmpeg.exe" set "IMAGEIO_FFMPEG_EXE=%~dp0ffmpeg.exe"
start "" "%~dp0{DIST_NAME}.exe"
"""
    bat_path = DIST_DIR / "启动.bat"
    bat_path.write_text(bat_content, encoding="utf-8")
    print(f"  [OK] 启动脚本: 启动.bat")

    # ── 6. 输出报告 ──
    step(f"6/6 打包报告 [{MODE_LABEL} 版]")
    exe_size = DIST_EXE.stat().st_size / (1024 * 1024)
    total_size = get_dir_size_mb(DIST_DIR)
    ffmpeg_file = DIST_DIR / "ffmpeg.exe"
    ffmpeg_size = ffmpeg_file.stat().st_size / (1024 * 1024) if ffmpeg_file.exists() else 0

    print(f"  构建模式 : {MODE_LABEL} 版")
    print(f"  输出目录 : {DIST_DIR}")
    print(f"  主程序   : {exe_size:.1f} MB")
    print(f"  FFmpeg   : {ffmpeg_size:.1f} MB")
    print(f"  总大小   : {total_size:.1f} MB")
    print()
    print(f"  ✅ 打包完成！进入 dist/{DIST_NAME}/ 双击 启动.bat 即可运行")
    print(f"  📦 分享方式：将整个 {DIST_NAME} 文件夹压缩为 zip")
    print(f"  ⚡ onedir 模式：启动瞬间完成，无解压等待")
    print(f"  📝 首次使用时会自动下载 Whisper 模型 (~140MB)")
    print()

    # 清理 build 临时目录（可选，保留可加速下次增量构建）
    build_dir = PROJECT_ROOT / "build"
    if build_dir.exists():
        shutil.rmtree(build_dir, ignore_errors=True)
        print(f"  [OK] 已清理临时构建目录 build/")


if __name__ == "__main__":
    build()

