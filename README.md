# 🎬 视频语音识别 & 字幕生成工具

一个基于 Python 的桌面 GUI 应用，功能包括：

- 🎤 **语音转文字** — 使用 OpenAI Whisper 本地模型，将视频中的语音转为文字
- 📝 **字幕生成** — 自动生成 SRT 格式字幕文件，可直接导入播放器
- 🤖 **AI 内容总结** — 调用大模型对视频内容进行多维度总结
  - 📄 整体概括
  - 🔑 要点提炼
  - ⏱️ 分段摘要

---

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

> ⚠️ **注意**: Whisper 首次运行时会自动下载模型文件，请确保网络畅通。
> 如需使用 GPU 加速，请安装 CUDA 版本的 PyTorch。

### 2. 运行应用

```bash
python main.py
```

### 3. 配置

首次使用请先在 **设置** 页面配置：

- **LLM API**: 填写 API Key、接口地址和模型名称
- **Whisper**: 选择模型大小（建议 `base` 或 `small`）和语言

> 支持所有兼容 OpenAI 接口的大模型服务（OpenAI / 阿里百炼 / DeepSeek / 本地 ollama 等）

---

## 📁 项目结构

```
视频语音识别/
├── main.py                      # 入口文件
├── config.py                    # 全局配置管理
├── requirements.txt             # 依赖列表
├── config/                      # 配置存储目录
│   └── settings.json
├── core/                        # 核心业务逻辑
│   ├── audio_extractor.py       # 视频音频提取
│   ├── speech_recognizer.py     # Whisper 语音识别
│   ├── subtitle_generator.py    # SRT 字幕生成
│   └── summarizer.py            # LLM 内容总结
├── gui/                         # 图形界面
│   ├── main_window.py           # 主窗口
│   └── worker_threads.py        # 后台处理线程
├── output/                      # 输出目录
└── README.md
```

---

## 📦 技术栈

| 组件 | 技术 |
|------|------|
| GUI 框架 | PyQt6 |
| 语音识别 | OpenAI Whisper |
| 音频提取 | MoviePy + FFmpeg |
| 大模型 | OpenAI 兼容 API |
| 字幕格式 | SRT (SubRip) |

---

## 🔧 支持的视频格式

- MP4、AVI、MKV、MOV、FLV、WMV、WebM 等常见格式

---

## 📝 使用流程

1. 点击「选择视频」选择要处理的视频文件
2. （可选）勾选「启用 LLM 总结」以生成 AI 总结
3. 点击「开始处理」
4. 等待处理完成后，查看:
   - **转写文本** — 完整的语音识别结果
   - **字幕文件** — 自动保存在 `output/` 目录下的 `.srt` 文件
   - **AI 总结** — 整体概括、要点提炼、分段摘要

---

## ⚙️ Whisper 模型选择参考

| 模型 | 参数量 | 显存需求 | 速度 | 准确度 | 推荐场景 |
|------|--------|----------|------|--------|----------|
| tiny | 39M | ~1GB | 最快 | 一般 | 快速预览 |
| base | 74M | ~1GB | 快 | 较好 | 日常使用 |
| small | 244M | ~2GB | 中等 | 好 | 推荐 |
| medium | 769M | ~5GB | 较慢 | 很好 | 高要求 |
| large | 1550M | ~10GB | 慢 | 最好 | 专业场景 |

---

## � 打包给好友

### 一键打包

```bash
python build.py
```

打包完成后，在 `dist/` 目录中找到 **三个文件**，压缩成 zip 发给好友：

- `视频语音识别工具.exe`（~2.4GB，单文件所有依赖）
- `ffmpeg.exe`（视频音频提取）
- `启动.bat`（双击启动）

### 好友使用方法

1. 解压 zip 文件
2. 双击 `启动.bat` 运行
3. 首次运行会自动下载 Whisper 模型（~140MB），请确保网络畅通
4. 在设置页配置 LLM API Key（如需使用总结功能）

### 打包说明

| 项目 | 说明 |
|------|------|
| 输出格式 | 单文件 EXE（含 Python + PyTorch CUDA + PyQt6 + Whisper） |
| 打包工具 | PyInstaller |
| GPU 支持 | 自动检测打包 CUDA 库（RTX 4060 亲测可用） |
| FFmpeg | 自动复制到 dist/ffmpeg.exe |
| Python | 无需安装，全部打包进 exe |

> ⚠️ 好友的电脑如果没有 NVIDIA 显卡，Whisper 会自动回退 CPU 运行。

---

## �📄 License

MIT License
