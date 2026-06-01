# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller 打包配置 — CPU 专用版（体积更小，无需 CUDA Toolkit）
使用方法: pyinstaller build_cpu.spec
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path.cwd()

# ── 收集 imageio 数据文件（插件/后端需要） ─────────────────
from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata
IMAGEIO_DATAS = collect_data_files('imageio')
# whisper 模型数据文件（mel_filters.npz 等，语音识别必需）
WHISPER_DATAS = collect_data_files('whisper')
# 包的 .dist-info 元数据（importlib.metadata.version() 需要，缺失会崩溃）
PKG_METADATA = (
    copy_metadata('imageio') +
    copy_metadata('moviepy') +
    copy_metadata('numpy') +
    copy_metadata('tiktoken') +
    copy_metadata('Pillow') +
    copy_metadata('certifi')
)
# yt-dlp 全部子模块（运行时动态加载，必须显式收集）
YTDLP_ALL_SUBMODS = collect_submodules('yt_dlp')
# yt-dlp 网络层依赖子模块（requests/urllib3 有大量动态导入）
NETWORK_SUBMODS = (
    collect_submodules('requests') +
    collect_submodules('urllib3') +
    collect_submodules('certifi') +
    collect_submodules('websockets')
)
# SSL 证书数据文件（certifi 的 cacert.pem，HTTPS 必需）
CERTIFI_DATAS = collect_data_files('certifi')
# yt-dlp 数据文件
YTDLP_DATAS = collect_data_files('yt_dlp')

# ── CPU 模式：强制禁用 CUDA ─────────────────────────────────
HAS_CUDA = False

# ── 隐藏导入（PyInstaller 无法自动检测的模块） ──────────────
HIDDEN_IMPORTS = [
    # PyQt6
    'PyQt6.QtCore', 'PyQt6.QtGui', 'PyQt6.QtWidgets', 'PyQt6.sip',

    # whisper + tiktoken
    'whisper', 'whisper.tokenizer', 'whisper.model',
    'whisper.decoding', 'whisper.audio', 'whisper.transcribe',
    'whisper.normalizers', 'whisper.normalizers.english',
    'tiktoken', 'tiktoken_ext', 'tiktoken_ext.openai_public',

    # moviepy
    'moviepy', 'moviepy.video', 'moviepy.audio',
    'moviepy.video.io', 'moviepy.audio.io',
    'imageio_ffmpeg',

    # LLM (openai SDK)
    'openai', 'httpx', 'httpcore',

    # yt-dlp (视频下载) — 由 YTDLP_ALL_SUBMODS 统一收集全部子模块
    # yt-dlp 网络层依赖（必须打包，否则无法解析链接）
    'requests', 'urllib3', 'certifi', 'websockets',

    # 字幕处理
    'srt',

    # 项目核心模块
    'config',
    'core', 'core.audio_extractor', 'core.speech_recognizer',
    'core.subtitle_generator', 'core.summarizer',
    'core.translator', 'core.subtitle_styler', 'core.video_downloader',

    # GUI 模块
    'gui', 'gui.main_window', 'gui.worker_threads',

    # PyTorch（CPU 版）
    'torch', 'torch._C', 'torch.utils', 'torch.serialization',
    'numpy', 'numpy._core', 'numpy.random',

    # 标准库
    'wave', 'json', 'datetime', 'multiprocessing',
    'concurrent.futures', 'ctypes', 're', 'subprocess',

    # PIL
    'PIL', 'PIL.Image',
]

# ── 排除列表（仅排除确定不用的第三方框架，不碰标准库和依赖链模块） ──
EXCLUDES = [
    # ── CUDA Toolkit 运行时库（CPU 版不需要） ──
    'cublas', 'cublas.*',
    'cudnn', 'cudnn.*',
    'nccl', 'nccl.*',
    'nvtx', 'nvtx.*',
    'nvml', 'nvml.*',
    'nvidia', 'nvidia.*',
    'triton', 'triton.*',

    # 科学计算 / 数据分析（未使用）
    'matplotlib', 'matplotlib.*',
    'pandas', 'pandas.*',
    'scipy', 'scipy.*',

    # Jupyter 生态
    'jupyter', 'IPython', 'ipykernel', 'notebook', 'nbconvert',
    'jupyter_client', 'jupyter_core', 'nbformat', 'traitlets',
    'ipywidgets', 'widgetsnbextension',

    # ML 框架（未使用）
    'tensorflow', 'tensorflow.*', 'keras', 'keras.*',
    'sklearn', 'scikit-learn', 'scikit_image',
    'torchvision', 'torchvision.*',
    'torchaudio', 'torchaudio.*',
    'onnx', 'onnxruntime',

    # 图像处理（未使用）
    'cv2', 'opencv-python', 'opencv_contrib_python',
    'PIL.ImageTk',

    # 数据库（未使用）
    'sqlalchemy', 'alembic', 'psycopg2', 'pymysql',

    # Web 框架（未使用）
    'flask', 'django', 'fastapi', 'starlette', 'uvicorn',
    'tornado', 'aiohttp',
    'grpc', 'grpc.*',

    # 其他大型第三方库（未使用）
    'pygame', 'pygame.*',
    'lxml', 'lxml.*',
    'pyarrow', 'pyarrow.*',
    'h5py', 'h5py.*',
    'playwright', 'selenium',
    'tkinter', '_tkinter',
]

# ── 排除 UPX 压缩的大文件 ──────────────────────────────────
UPX_EXCLUDE = [
    'torch_cpu*.dll',
    'python*.dll',
    'Qt6*.dll',
]

# ═════════════════════════════════════════════════════════════
#  Analysis
# ═════════════════════════════════════════════════════════════
a = Analysis(
    ['main.py'],
    pathex=[str(PROJECT_ROOT)],
    binaries=[],
    datas=[
        ('icon.ico', '.'),
        ('config', 'config'),
    ] + IMAGEIO_DATAS + WHISPER_DATAS + YTDLP_DATAS + CERTIFI_DATAS + PKG_METADATA,
    hiddenimports=HIDDEN_IMPORTS + YTDLP_ALL_SUBMODS + NETWORK_SUBMODS,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=EXCLUDES,
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=None)

# ── CPU 模式：不收集 CUDA DLL ───────────────────────────────
# （HAS_CUDA=False，跳过整个 CUDA DLL 收集逻辑）

# ═════════════════════════════════════════════════════════════
#  onedir 模式
# ═════════════════════════════════════════════════════════════
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='视频语音识别工具_CPU',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=UPX_EXCLUDE,
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='icon.ico',
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=UPX_EXCLUDE,
    name='视频语音识别工具_CPU',
)
