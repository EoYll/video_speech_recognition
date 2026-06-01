"""
主窗口 — PyQt6 GUI
"""
import sys
import os
from pathlib import Path

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTextEdit, QProgressBar, QFileDialog,
    QTabWidget, QGroupBox, QLineEdit, QComboBox, QMessageBox,
    QCheckBox, QSplitter, QStatusBar, QListWidget, QListWidgetItem,
    QScrollArea,
)
from PyQt6.QtCore import Qt, QObject, pyqtSignal
from PyQt6.QtGui import QIcon, QColor, QTextCursor, QShortcut, QKeySequence

from config import load_config, save_config
from gui.worker_threads import (
    ProcessWorker, ModelLoadWorker, SummaryWorker,
    TranslateWorker, DownloadWorker, SubtitleStyleWorker, VideoInfoWorker,
)

# 应用图标路径（兼容开发环境和 PyInstaller 打包）
def _get_icon_path() -> str:
    import sys
    if getattr(sys, 'frozen', False):
        # PyInstaller 打包：图标在 exe 同目录
        return str(Path(sys.executable).parent / "icon.ico")
    else:
        return str(Path(__file__).parent.parent / "icon.ico")

_ICON_PATH = _get_icon_path()

# 样式表 —— 科幻 / 赛博朋克风格
STYLE_SHEET = """
QMainWindow {
    background-color: #06080d;
}
QWidget {
    color: #d8f0f0;
    font-size: 13px;
    font-family: "Consolas", "Microsoft YaHei", monospace;
}
QGroupBox {
    border: 1px solid #0f3a4a;
    border-radius: 2px;
    margin-top: 14px;
    padding-top: 18px;
    font-size: 14px;
    font-weight: bold;
    color: #d8f0f0;
    background-color: #080e14;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 14px;
    padding: 0 8px;
    color: #00ffc8;
}
QPushButton {
    background-color: #0a1620;
    border: 1px solid #0f3a4a;
    border-radius: 2px;
    padding: 6px 12px;
    color: #c8e8e8;
    font-weight: bold;
    min-height: 22px;
    letter-spacing: 1px;
}
QPushButton:hover {
    background-color: #0d2030;
    border-color: #00ffc8;
    color: #00ffc8;
}
QPushButton:pressed {
    background-color: #051015;
    border-color: #00aa99;
}
QPushButton:disabled {
    background-color: #0a1018;
    border-color: #112233;
    color: #446666;
}
QPushButton#btnPrimary {
    background-color: #0a1a20;
    border: 1px solid #00ffc8;
    color: #00ffc8;
    font-size: 15px;
    padding: 10px 24px;
    letter-spacing: 2px;
}
QPushButton#btnPrimary:hover {
    background-color: #0d2530;
    border-color: #33ffd6;
    color: #33ffd6;
}
QPushButton#btnPrimary:disabled {
    background-color: #0a1018;
    border: 1px solid #1a2a35;
    color: #446666;
}
QLineEdit, QComboBox {
    background-color: #0a1018;
    border: 1px solid #0f3a4a;
    border-radius: 2px;
    padding: 6px 12px;
    color: #d8f0f0;
    min-height: 20px;
    font-family: "Consolas", "Microsoft YaHei", monospace;
}
QLineEdit:focus, QComboBox:focus {
    border-color: #00ffc8;
}
QComboBox::drop-down {
    border: none;
    padding-right: 8px;
}
QComboBox QAbstractItemView {
    background-color: #0a1018;
    border: 1px solid #0f3a4a;
    selection-background-color: #0d2530;
    color: #d8f0f0;
}
QTextEdit {
    background-color: #050810;
    border: 1px solid #0f3a4a;
    border-radius: 2px;
    padding: 10px;
    color: #d8f0f0;
    font-family: "Consolas", "Microsoft YaHei", monospace;
    selection-background-color: #0d3040;
}
QProgressBar {
    border: 1px solid #0f3a4a;
    border-radius: 1px;
    text-align: center;
    background-color: #0a1018;
    color: #d8f0f0;
    min-height: 18px;
    font-size: 11px;
}
QProgressBar::chunk {
    background-color: #00ffc8;
    border-radius: 1px;
}
QTabWidget::pane {
    border: 1px solid #0f3a4a;
    border-radius: 2px;
    background-color: #080e14;
}
QTabBar::tab {
    background-color: #0a1018;
    border: 1px solid #0f3a4a;
    border-bottom: none;
    padding: 8px 24px;
    margin-right: 1px;
    color: #668899;
    letter-spacing: 1px;
}
QTabBar::tab:selected {
    background-color: #080e14;
    color: #00ffc8;
    font-weight: bold;
    border-bottom: 2px solid #00ffc8;
}
QStatusBar {
    background-color: #0a1018;
    color: #88aaaa;
    border-top: 1px solid #0f3a4a;
}
QSplitter::handle {
    background-color: #0f3a4a;
    width: 1px;
}
QLabel#titleLabel {
    font-size: 22px;
    font-weight: bold;
    color: #00ffc8;
    letter-spacing: 3px;
    padding: 4px 0;
    background: transparent;
}
QLabel {
    background: transparent;
}
QCheckBox {
    color: #c8e8e8;
    spacing: 6px;
    background: transparent;
}
QCheckBox::indicator {
    width: 14px;
    height: 14px;
    border: 1px solid #0f3a4a;
    background-color: #0a1018;
}
QCheckBox::indicator:checked {
    background-color: #00ffc8;
    border-color: #00ffc8;
}
QCheckBox#llmToggle {
    color: #00ffc8;
    font-size: 14px;
    font-weight: bold;
    spacing: 10px;
    padding: 4px 10px;
    border: 1px solid #0f3a4a;
    border-radius: 2px;
    background-color: transparent;
}
QCheckBox#llmToggle:hover {
    border-color: #00ffc8;
    background-color: #0a1620;
}
QCheckBox#llmToggle::indicator {
    width: 36px;
    height: 20px;
    border-radius: 10px;
    border: 1px solid #334455;
    background-color: #0a1018;
}
QCheckBox#llmToggle::indicator:checked {
    background-color: #00ffc8;
    border-color: #00ffc8;
}
QCheckBox#llmToggle::indicator:unchecked {
    background-color: #1a2a35;
    border-color: #334455;
}
QScrollBar:vertical {
    background: #06080d;
    width: 8px;
    border: none;
}
QScrollBar::handle:vertical {
    background: #1a3040;
    min-height: 30px;
    border-radius: 4px;
}
QScrollBar::handle:vertical:hover {
    background: #00ffc8;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
QScrollBar:horizontal {
    background: #06080d;
    height: 8px;
    border: none;
}
QScrollBar::handle:horizontal {
    background: #1a3040;
    min-width: 30px;
    border-radius: 4px;
}
QScrollBar::handle:horizontal:hover {
    background: #00ffc8;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
}
QScrollArea {
    background-color: #080e14;
    border: none;
}
QMessageBox {
    background-color: #080e14;
    color: #d8f0f0;
}
QMessageBox QLabel {
    color: #d8f0f0;
    font-size: 13px;
}
QMessageBox QPushButton {
    background-color: #0a1620;
    border: 1px solid #0f3a4a;
    border-radius: 2px;
    padding: 6px 18px;
    color: #c8e8e8;
    font-weight: bold;
    min-width: 70px;
}
QMessageBox QPushButton:hover {
    background-color: #0d2030;
    border-color: #00ffc8;
    color: #00ffc8;
}
QDialog {
    background-color: #080e14;
}
"""

# 浅色模式样式表
STYLE_SHEET_LIGHT = """
QMainWindow {
    background-color: #f0f2f5;
}
QWidget {
    color: #333333;
    font-size: 13px;
    font-family: "Consolas", "Microsoft YaHei", monospace;
}
QGroupBox {
    border: 1px solid #c0c4cc;
    border-radius: 2px;
    margin-top: 14px;
    padding-top: 18px;
    font-size: 14px;
    font-weight: bold;
    color: #333333;
    background-color: #ffffff;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 14px;
    padding: 0 8px;
    color: #0066cc;
}
QPushButton {
    background-color: #e8ecf1;
    border: 1px solid #c0c4cc;
    border-radius: 2px;
    padding: 6px 12px;
    color: #333333;
    font-weight: bold;
    min-height: 22px;
    letter-spacing: 1px;
}
QPushButton:hover {
    background-color: #d0d8e0;
    border-color: #0066cc;
    color: #0066cc;
}
QPushButton:pressed {
    background-color: #c0c8d0;
    border-color: #004499;
}
QPushButton:disabled {
    background-color: #e8ecf1;
    border-color: #d0d4dc;
    color: #aaaaaa;
}
QPushButton#btnPrimary {
    background-color: #0066cc;
    border: 1px solid #0066cc;
    color: #ffffff;
    font-size: 15px;
    padding: 10px 24px;
    letter-spacing: 2px;
}
QPushButton#btnPrimary:hover {
    background-color: #0055aa;
    border-color: #0055aa;
    color: #ffffff;
}
QPushButton#btnPrimary:disabled {
    background-color: #aac4e0;
    border: 1px solid #c0d0e0;
    color: #cccccc;
}
QLineEdit, QComboBox {
    background-color: #ffffff;
    border: 1px solid #c0c4cc;
    border-radius: 2px;
    padding: 6px 12px;
    color: #333333;
    min-height: 20px;
    font-family: "Consolas", "Microsoft YaHei", monospace;
}
QLineEdit:focus, QComboBox:focus {
    border-color: #0066cc;
}
QComboBox::drop-down {
    border: none;
    padding-right: 8px;
}
QComboBox QAbstractItemView {
    background-color: #ffffff;
    border: 1px solid #c0c4cc;
    selection-background-color: #0066cc;
    color: #333333;
}
QTextEdit {
    background-color: #ffffff;
    border: 1px solid #c0c4cc;
    border-radius: 2px;
    padding: 10px;
    color: #333333;
    font-family: "Consolas", "Microsoft YaHei", monospace;
    selection-background-color: #0066cc;
    selection-color: #ffffff;
}
QProgressBar {
    border: 1px solid #c0c4cc;
    border-radius: 1px;
    text-align: center;
    background-color: #e8ecf1;
    color: #333333;
    min-height: 18px;
    font-size: 11px;
}
QProgressBar::chunk {
    background-color: #0066cc;
    border-radius: 1px;
}
QTabWidget::pane {
    border: 1px solid #c0c4cc;
    border-radius: 2px;
    background-color: #ffffff;
}
QTabBar::tab {
    background-color: #e8ecf1;
    border: 1px solid #c0c4cc;
    border-bottom: none;
    padding: 8px 24px;
    margin-right: 1px;
    color: #666666;
    letter-spacing: 1px;
}
QTabBar::tab:selected {
    background-color: #ffffff;
    color: #0066cc;
    font-weight: bold;
    border-bottom: 2px solid #0066cc;
}
QStatusBar {
    background-color: #e8ecf1;
    color: #666666;
    border-top: 1px solid #c0c4cc;
}
QSplitter::handle {
    background-color: #c0c4cc;
    width: 1px;
}
QLabel#titleLabel {
    font-size: 22px;
    font-weight: bold;
    color: #0066cc;
    letter-spacing: 3px;
    padding: 4px 0;
    background: transparent;
}
QLabel {
    background: transparent;
}
QCheckBox {
    color: #333333;
    spacing: 6px;
    background: transparent;
}
QCheckBox::indicator {
    width: 14px;
    height: 14px;
    border: 1px solid #c0c4cc;
    background-color: #ffffff;
}
QCheckBox::indicator:checked {
    background-color: #0066cc;
    border-color: #0066cc;
}
QCheckBox#llmToggle {
    color: #0066cc;
    font-size: 14px;
    font-weight: bold;
    spacing: 10px;
    padding: 4px 10px;
    border: 1px solid #c0c4cc;
    border-radius: 2px;
    background-color: transparent;
}
QCheckBox#llmToggle:hover {
    border-color: #0066cc;
    background-color: #e8ecf1;
}
QCheckBox#llmToggle::indicator {
    width: 36px;
    height: 20px;
    border-radius: 10px;
    border: 1px solid #c0c4cc;
    background-color: #d0d4dc;
}
QCheckBox#llmToggle::indicator:checked {
    background-color: #0066cc;
    border-color: #0066cc;
}
QCheckBox#llmToggle::indicator:unchecked {
    background-color: #d0d4dc;
    border-color: #c0c4cc;
}
QScrollBar:vertical {
    background: #f0f2f5;
    width: 8px;
    border: none;
}
QScrollBar::handle:vertical {
    background: #c0c4cc;
    min-height: 30px;
    border-radius: 4px;
}
QScrollBar::handle:vertical:hover {
    background: #0066cc;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
QScrollBar:horizontal {
    background: #f0f2f5;
    height: 8px;
    border: none;
}
QScrollBar::handle:horizontal {
    background: #c0c4cc;
    min-width: 30px;
    border-radius: 4px;
}
QScrollBar::handle:horizontal:hover {
    background: #0066cc;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
}
QScrollArea {
    background-color: #ffffff;
    border: none;
}
QListWidget {
    background-color: #ffffff;
    border: 1px solid #c0c4cc;
    border-radius: 2px;
    color: #666666;
    font-size: 11px;
}
QListWidget::item {
    padding: 2px 8px;
    border-bottom: 1px solid #e8ecf1;
}
QMessageBox {
    background-color: #ffffff;
    color: #333333;
}
QMessageBox QLabel {
    color: #333333;
    font-size: 13px;
}
QMessageBox QPushButton {
    background-color: #e8ecf1;
    border: 1px solid #c0c4cc;
    border-radius: 2px;
    padding: 6px 18px;
    color: #333333;
    font-weight: bold;
    min-width: 70px;
}
QMessageBox QPushButton:hover {
    background-color: #d0d8e0;
    border-color: #0066cc;
    color: #0066cc;
}
QDialog {
    background-color: #ffffff;
}
"""

# ── 主题工具函数 ──

def _detect_system_theme() -> str:
    """检测操作系统当前主题，返回 'light' 或 'dark'"""
    if sys.platform == 'win32':
        try:
            import winreg
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
            )
            value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            winreg.CloseKey(key)
            return "light" if value == 1 else "dark"
        except Exception:
            return "dark"
    elif sys.platform == 'darwin':
        import subprocess
        try:
            result = subprocess.run(
                ["defaults", "read", "-g", "AppleInterfaceStyle"],
                capture_output=True, text=True
            )
            return "dark" if result.returncode == 0 and "Dark" in result.stdout else "light"
        except Exception:
            return "light"
    else:
        # Linux: 尝试通过 gsettings 检测
        try:
            result = subprocess.run(
                ["gsettings", "get", "org.gnome.desktop.interface", "gtk-theme"],
                capture_output=True, text=True
            )
            return "dark" if result.returncode == 0 and "dark" in result.stdout.lower() else "light"
        except Exception:
            return "light"


def _resolve_theme(theme_setting: str) -> str:
    """根据配置解析实际主题（'system' 时自动检测）"""
    if theme_setting == "system":
        return _detect_system_theme()
    return theme_setting  # "light" 或 "dark"


class ConsoleRedirector(QObject):
    """标准输出/错误重定向器 —— 将 print 内容发射为 Qt 信号"""
    text_written = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._buffer = ""

    def write(self, text: str):
        if text and text.strip():
            self.text_written.emit(text.rstrip("\n"))

    def flush(self):
        pass


class SettingsTab(QWidget):
    """设置页面"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = load_config()
        self._init_ui()
        self._load_config_to_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)

        # === LLM 设置 ===
        llm_group = QGroupBox("LLM 大模型设置")
        llm_layout = QVBoxLayout(llm_group)

        # API Key
        llm_layout.addWidget(QLabel("API Key:"))
        self.api_key_input = QLineEdit()
        self.api_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key_input.setPlaceholderText("输入你的 API Key...")
        llm_layout.addWidget(self.api_key_input)

        # Base URL
        llm_layout.addWidget(QLabel("API 地址 (Base URL):"))
        self.base_url_input = QLineEdit()
        self.base_url_input.setPlaceholderText("https://api.openai.com/v1")
        llm_layout.addWidget(self.base_url_input)

        # Model
        llm_layout.addWidget(QLabel("模型名称:"))
        self.model_input = QLineEdit()
        self.model_input.setPlaceholderText("gpt-3.5-turbo / deepseek-chat / qwen-turbo ...")
        llm_layout.addWidget(self.model_input)

        layout.addWidget(llm_group)

        # === Whisper 设置 ===
        whisper_group = QGroupBox("Whisper 语音识别设置")
        whisper_layout = QVBoxLayout(whisper_group)

        whisper_layout.addWidget(QLabel("模型大小 (越大越准，但越慢):"))
        self.model_size_combo = QComboBox()
        self.model_size_combo.addItems([
            "tiny", "base", "small", "medium", "large"
        ])
        self.model_size_combo.setToolTip(
            "tiny: ~1GB显存 | base: ~1GB | small: ~2GB | medium: ~5GB | large: ~10GB"
        )
        whisper_layout.addWidget(self.model_size_combo)

        whisper_layout.addWidget(QLabel("语言 (留空 = 自动检测):"))
        self.language_combo = QComboBox()
        self.language_combo.addItem("自动检测", "")
        self.language_combo.addItem("中文", "zh")
        self.language_combo.addItem("English", "en")
        self.language_combo.addItem("日本語", "ja")
        self.language_combo.addItem("한국어", "ko")
        whisper_layout.addWidget(self.language_combo)

        layout.addWidget(whisper_group)

        # 保存按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        save_btn = QPushButton("[ 保存设置 ]")
        save_btn.setObjectName("btnPrimary")
        save_btn.setMinimumWidth(130)
        save_btn.clicked.connect(self._save_settings)
        btn_layout.addWidget(save_btn)

        layout.addLayout(btn_layout)
        layout.addStretch()

    def _load_config_to_ui(self):
        """将配置加载到 UI"""
        llm = self.config.get("llm", {})
        self.api_key_input.setText(llm.get("api_key", ""))
        self.base_url_input.setText(llm.get("base_url", "https://api.openai.com/v1"))
        self.model_input.setText(llm.get("model", "gpt-3.5-turbo"))

        whisper = self.config.get("whisper", {})
        model_size = whisper.get("model_size", "base")
        idx = self.model_size_combo.findText(model_size)
        if idx >= 0:
            self.model_size_combo.setCurrentIndex(idx)

        lang = whisper.get("language", "")
        for i in range(self.language_combo.count()):
            if self.language_combo.itemData(i) == lang:
                self.language_combo.setCurrentIndex(i)
                break

    def _save_settings(self):
        """保存设置"""
        self.config["llm"] = {
            "api_key": self.api_key_input.text().strip(),
            "base_url": self.base_url_input.text().strip(),
            "model": self.model_input.text().strip(),
        }
        self.config["whisper"] = {
            "model_size": self.model_size_combo.currentText(),
            "language": self.language_combo.currentData(),
        }
        save_config(self.config)
        QMessageBox.information(self, "成功", "设置已保存")


class MainWindow(QMainWindow):
    """主窗口"""

    def __init__(self):
        super().__init__()
        self.config = load_config()
        self.whisper_model = None
        self.current_video_path = None
        self.worker: ProcessWorker | None = None
        self.model_loader: ModelLoadWorker | None = None
        self.summary_worker: SummaryWorker | None = None
        self.translate_worker: TranslateWorker | None = None
        self.download_worker: DownloadWorker | None = None
        self.style_worker: SubtitleStyleWorker | None = None
        self.video_info_worker: VideoInfoWorker | None = None

        # 保存最近一次识别结果，用于重新生成总结
        self.last_full_text: str | None = None
        self.last_timeline_text: str | None = None
        self.last_device_info: str = ""  # GPU/CPU 信息
        self.last_srt_path: str | None = None  # 最近生成的字幕路径
        self.last_detected_lang: str | None = None  # Whisper 检测的源语言

        # 批量处理队列
        self.batch_queue: list[str] = []       # 待处理视频路径列表
        self.batch_index: int = 0              # 当前处理到的位置
        self.batch_results: list[dict] = []    # 已完成的结果
        self._batch_running: bool = False      # 是否正在批量处理中

        self._init_ui()
        self._update_status("就绪 — 请选择视频文件开始")

        # 根据配置初始化应用主题
        saved_theme = self.config.get("appearance", {}).get("theme", "system")
        for i in range(self.app_theme_combo.count()):
            if self.app_theme_combo.itemData(i) == saved_theme:
                self.app_theme_combo.blockSignals(True)
                self.app_theme_combo.setCurrentIndex(i)
                self.app_theme_combo.blockSignals(False)
                break
        self._apply_app_theme(saved_theme)

    @staticmethod
    def _wrap_scroll(widget: QWidget) -> QScrollArea:
        """将组件包裹在滚动区域中"""
        scroll = QScrollArea()
        scroll.setWidget(widget)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        return scroll

    def _init_ui(self):
        self.setWindowTitle("视频语音识别与字幕生成工具")
        self.setMinimumSize(1000, 700)
        self.resize(1200, 820)

        # 中心组件
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(16, 12, 16, 8)
        main_layout.setSpacing(8)

        # 标题
        title = QLabel("视频语音识别与字幕生成工具")
        title.setObjectName("titleLabel")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(title)

        # === 工具栏 ===
        toolbar = QHBoxLayout()
        toolbar.setSpacing(6)

        btn_min_w = 110  # 按钮最小宽度

        self.select_btn = QPushButton("[ 选择视频 ]")
        self.select_btn.setMinimumWidth(btn_min_w)
        self.select_btn.setToolTip("选择单个或多个视频文件（Ctrl+点击多选）")
        self.select_btn.clicked.connect(self._select_video)
        toolbar.addWidget(self.select_btn)

        self.clear_queue_btn = QPushButton("[ 清空队列 ]")
        self.clear_queue_btn.setMinimumWidth(btn_min_w)
        self.clear_queue_btn.setToolTip("清空批量处理队列")
        self.clear_queue_btn.clicked.connect(self._clear_batch_queue)
        self.clear_queue_btn.setEnabled(False)
        toolbar.addWidget(self.clear_queue_btn)

        self.video_label = QLabel("尚未选择视频文件")
        self.video_label.setStyleSheet("color: #668899; background: transparent;")
        toolbar.addWidget(self.video_label, stretch=1)

        self.summarize_check = QCheckBox("LLM总结")
        self.summarize_check.setObjectName("llmToggle")
        self.summarize_check.setChecked(True)
        self.summarize_check.setToolTip("启用后自动调用大模型生成内容总结")
        toolbar.addWidget(self.summarize_check)

        self.re_summary_btn = QPushButton("[ 重新总结 ]")
        self.re_summary_btn.setMinimumWidth(btn_min_w)
        self.re_summary_btn.setToolTip("使用已识别的文本重新生成 LLM 总结")
        self.re_summary_btn.clicked.connect(self._re_generate_summary)
        self.re_summary_btn.setEnabled(False)
        toolbar.addWidget(self.re_summary_btn)

        self.start_btn = QPushButton(">> 开始处理 <<")
        self.start_btn.setObjectName("btnPrimary")
        self.start_btn.setMinimumWidth(130)
        self.start_btn.clicked.connect(self._start_processing)
        self.start_btn.setEnabled(False)
        toolbar.addWidget(self.start_btn)

        self.console_toggle_btn = QPushButton("[ 控制台 ]")
        self.console_toggle_btn.setCheckable(True)
        self.console_toggle_btn.setChecked(True)
        self.console_toggle_btn.setMinimumWidth(btn_min_w)
        self.console_toggle_btn.setToolTip("显示/隐藏底部控制台输出面板")
        self.console_toggle_btn.clicked.connect(self._toggle_console)
        toolbar.addWidget(self.console_toggle_btn)

        # 主题切换
        self.app_theme_combo = QComboBox()
        self.app_theme_combo.addItem("🌓 随系统", "system")
        self.app_theme_combo.addItem("☀ 浅色", "light")
        self.app_theme_combo.addItem("🌙 暗色", "dark")
        self.app_theme_combo.setToolTip("切换界面主题（浅色/暗色/随系统）")
        self.app_theme_combo.setFixedWidth(120)
        self.app_theme_combo.currentIndexChanged.connect(self._on_app_theme_changed)
        toolbar.addWidget(self.app_theme_combo)

        main_layout.addLayout(toolbar)

        # GPU/设备信息
        self.device_label = QLabel("")
        self.device_label.setStyleSheet("color: #88aaaa; font-size: 11px; padding: 0 4px;")
        main_layout.addWidget(self.device_label)

        # === 批量处理队列 ===
        self.queue_list = QListWidget()
        self.queue_list.setMaximumHeight(100)
        self.queue_list.setVisible(False)
        self.queue_list.setStyleSheet("""
            QListWidget {
                background-color: #080e14;
                border: 1px solid #0f3a4a;
                border-radius: 2px;
                color: #889999;
                font-size: 11px;
            }
            QListWidget::item {
                padding: 2px 8px;
                border-bottom: 1px solid #0a1520;
            }
        """)
        main_layout.addWidget(self.queue_list)

        # === 进度条 ===
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        main_layout.addWidget(self.progress_bar)

        # 进度文字
        self.progress_label = QLabel("")
        self.progress_label.setStyleSheet("color: #a0d0d0; font-size: 12px;")
        self.progress_label.setVisible(False)
        main_layout.addWidget(self.progress_label)

        # === 主内容区 + 控制台（使用分割器，缩放时比例不变） ===
        self.main_splitter = QSplitter(Qt.Orientation.Vertical)
        self.main_splitter.setChildrenCollapsible(False)

        # 主内容区
        self.tab_widget = QTabWidget()
        self.tab_widget.setMinimumHeight(350)  # 确保处理结果页有足够空间

        # Tab 1: 处理结果
        self.result_tab = QWidget()
        self._init_result_tab()
        self.tab_widget.addTab(self._wrap_scroll(self.result_tab), "处理结果")

        # Tab 2: 设置
        self.settings_tab = SettingsTab()
        self.tab_widget.addTab(self._wrap_scroll(self.settings_tab), "设置")

        # Tab 3: 视频下载
        self.download_tab = self._create_download_tab()
        self.tab_widget.addTab(self._wrap_scroll(self.download_tab), "视频下载")

        # Tab 4: 字幕样式
        self.style_tab = self._create_style_tab()
        self.tab_widget.addTab(self._wrap_scroll(self.style_tab), "字幕样式")

        self.main_splitter.addWidget(self.tab_widget)

        # === 控制台输出面板 ===
        self.console_group = QGroupBox("控制台输出")
        console_layout = QVBoxLayout(self.console_group)
        console_layout.setContentsMargins(6, 6, 6, 6)
        console_layout.setSpacing(4)

        self.console_output = QTextEdit()
        self.console_output.setReadOnly(True)
        self.console_output.setPlaceholderText("运行日志将显示在这里...")
        self.console_output.setStyleSheet("""
            QTextEdit {
                background-color: #020408;
                border: 1px solid #0a1a2a;
                border-radius: 2px;
                color: #88cccc;
                font-size: 11px;
                font-family: "Consolas", "Courier New", monospace;
                padding: 4px 8px;
            }
        """)
        console_layout.addWidget(self.console_output)

        # 控制台清空按钮
        console_toolbar = QHBoxLayout()
        console_toolbar.addStretch()
        self.clear_console_btn = QPushButton("[ 清空日志 ]")
        self.clear_console_btn.setMinimumWidth(90)
        self.clear_console_btn.clicked.connect(self.console_output.clear)
        console_toolbar.addWidget(self.clear_console_btn)
        console_layout.addLayout(console_toolbar)

        self.main_splitter.addWidget(self.console_group)

        # 设置初始比例：上部占 75%，控制台占 25%
        self.main_splitter.setStretchFactor(0, 3)
        self.main_splitter.setStretchFactor(1, 1)

        main_layout.addWidget(self.main_splitter, stretch=1)

        # === 快捷键 ===
        QShortcut(QKeySequence("Ctrl+O"), self, self._select_video)
        QShortcut(QKeySequence("Ctrl+Return"), self, self._start_processing)
        QShortcut(QKeySequence("Ctrl+E"), self, self._open_output_dir)

        # 状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_label = QLabel("就绪")
        self.status_bar.addWidget(self.status_label)

    def _init_result_tab(self):
        """初始化结果标签页"""
        layout = QVBoxLayout(self.result_tab)
        layout.setSpacing(16)

        # 上半部分：转写文本
        text_group = QGroupBox("语音转写结果")
        text_group.setMinimumHeight(140)
        text_layout = QVBoxLayout(text_group)

        # --- 信息栏（语言/时长/分段 + 操作按钮） ---
        info_layout = QHBoxLayout()
        info_layout.setSpacing(6)
        self.info_lang = QLabel("语言: -")
        self.info_duration = QLabel("时长: -")
        self.info_segments = QLabel("分段: -")
        info_layout.addWidget(self.info_lang)
        info_layout.addWidget(self.info_duration)
        info_layout.addWidget(self.info_segments)
        info_layout.addStretch()

        btn_w = 100
        copy_btn = QPushButton("[ 复制全文 ]")
        copy_btn.setMinimumWidth(btn_w)
        copy_btn.clicked.connect(self._copy_full_text)
        info_layout.addWidget(copy_btn)

        save_txt_btn = QPushButton("[ 保存文本 ]")
        save_txt_btn.setMinimumWidth(btn_w)
        save_txt_btn.clicked.connect(self._save_text)
        info_layout.addWidget(save_txt_btn)

        open_output_btn = QPushButton("[ 打开输出目录 ]")
        open_output_btn.setMinimumWidth(120)
        open_output_btn.setToolTip("在资源管理器中打开字幕输出目录")
        open_output_btn.clicked.connect(self._open_output_dir)
        info_layout.addWidget(open_output_btn)

        text_layout.addLayout(info_layout)

        self.text_display = QTextEdit()
        self.text_display.setReadOnly(True)
        self.text_display.setPlaceholderText("语音识别结果将显示在这里...")
        text_layout.addWidget(self.text_display)
        layout.addWidget(text_group, stretch=1)

        # 下半部分：总结
        summary_group = QGroupBox("AI 内容总结")
        summary_group.setMinimumHeight(180)
        summary_layout = QVBoxLayout(summary_group)
        self.summary_tabs = QTabWidget()
        self.summary_tabs.setTabPosition(QTabWidget.TabPosition.North)
        self.overall_text = QTextEdit()
        self.overall_text.setReadOnly(True)
        self.overall_text.setPlaceholderText("整体概括将显示在这里...")
        self.summary_tabs.addTab(self.overall_text, "整体概括")
        self.keypoints_text = QTextEdit()
        self.keypoints_text.setReadOnly(True)
        self.keypoints_text.setPlaceholderText("核心要点将显示在这里...")
        self.summary_tabs.addTab(self.keypoints_text, "要点提炼")
        self.segments_text = QTextEdit()
        self.segments_text.setReadOnly(True)
        self.segments_text.setPlaceholderText("分段摘要将显示在这里...")
        self.summary_tabs.addTab(self.segments_text, "分段摘要")
        summary_layout.addWidget(self.summary_tabs)

        summary_btn_layout = QHBoxLayout()
        summary_btn_layout.addStretch()
        copy_summary_btn = QPushButton("[ 复制全部总结 ]")
        copy_summary_btn.setMinimumWidth(120)
        copy_summary_btn.clicked.connect(self._copy_all_summaries)
        summary_btn_layout.addWidget(copy_summary_btn)
        summary_layout.addLayout(summary_btn_layout)
        layout.addWidget(summary_group, stretch=1)

        # === 翻译功能区 ===
        translate_group = QGroupBox("字幕翻译")
        translate_group.setMaximumHeight(100)
        translate_layout = QHBoxLayout(translate_group)
        translate_layout.setSpacing(8)
        # translate_layout.setContentsMargins(8, 4, 8, 4)

        translate_layout.addStretch()
        translate_layout.addWidget(QLabel("目标语言:"), alignment=Qt.AlignmentFlag.AlignVCenter)
        self.translate_lang_combo = QComboBox()
        self.translate_lang_combo.addItem("中文", "zh")
        self.translate_lang_combo.addItem("English", "en")
        self.translate_lang_combo.addItem("日本語", "ja")
        self.translate_lang_combo.addItem("한국어", "ko")
        self.translate_lang_combo.addItem("Français", "fr")
        self.translate_lang_combo.addItem("Deutsch", "de")
        self.translate_lang_combo.addItem("Español", "es")
        self.translate_lang_combo.setToolTip("选择字幕翻译的目标语言")
        self.translate_lang_combo.setFixedWidth(100)
        translate_layout.addWidget(self.translate_lang_combo, alignment=Qt.AlignmentFlag.AlignVCenter)

        self.translate_bilingual_check = QCheckBox("双语字幕")
        self.translate_bilingual_check.setChecked(True)
        self.translate_bilingual_check.setToolTip("勾选后生成原文+翻译的双语字幕")
        translate_layout.addWidget(self.translate_bilingual_check, alignment=Qt.AlignmentFlag.AlignVCenter)

        self.translate_btn = QPushButton("[ 翻译字幕 ]")
        self.translate_btn.setObjectName("btnPrimary")
        self.translate_btn.setMinimumWidth(110)
        self.translate_btn.clicked.connect(self._translate_subtitle)
        self.translate_btn.setEnabled(False)
        # self.translate_btn.setStyleSheet("margin-top: -10px;")   
        translate_layout.addWidget(self.translate_btn, alignment=Qt.AlignmentFlag.AlignVCenter)
        translate_layout.addStretch()

        layout.addWidget(translate_group)

    def _update_status(self, message: str):
        """更新状态栏"""
        self.status_label.setText(message)
        self.progress_label.setText(message)

    def _apply_app_theme(self, theme: str):
        """应用指定主题到整个应用"""
        app = QApplication.instance()
        if app is None:
            return

        try:
            resolved = _resolve_theme(theme)
            if resolved == "light":
                app.setStyleSheet(STYLE_SHEET_LIGHT)
                # 更新控制台样式
                self.console_output.setStyleSheet("""
                    QTextEdit {
                        background-color: #fafafa;
                        border: 1px solid #d0d4dc;
                        border-radius: 2px;
                        color: #333333;
                        font-size: 11px;
                        font-family: "Consolas", "Courier New", monospace;
                        padding: 4px 8px;
                    }
                """)
            else:
                app.setStyleSheet(STYLE_SHEET)
                self.console_output.setStyleSheet("""
                    QTextEdit {
                        background-color: #020408;
                        border: 1px solid #0a1a2a;
                        border-radius: 2px;
                        color: #88cccc;
                        font-size: 11px;
                        font-family: "Consolas", "Courier New", monospace;
                        padding: 4px 8px;
                    }
                """)
        except Exception:
            import traceback
            traceback.print_exc()

    def _on_app_theme_changed(self, idx: int):
        """用户切换应用主题时触发"""
        if idx < 0:
            return
        theme = self.app_theme_combo.currentData()
        if theme is None:
            return
        try:
            self._apply_app_theme(theme)
            # 保存到配置
            config = load_config()
            config.setdefault("appearance", {})["theme"] = theme
            save_config(config)
        except Exception:
            import traceback
            traceback.print_exc()

    def _toggle_console(self, checked: bool):
        """切换控制台面板显示/隐藏"""
        self.console_group.setVisible(checked)
        self.console_toggle_btn.setText("[ 控制台 ]" if checked else "[ 控制台 ]")
        if checked:
            self.console_toggle_btn.setStyleSheet("")
        else:
            self.console_toggle_btn.setStyleSheet("color: #446666; border-color: #112233;")

    def _append_console(self, text: str):
        """向控制台面板追加输出（线程安全）"""
        from datetime import datetime
        ts = datetime.now().strftime("%H:%M:%S")
        # HTML 着色：标签高亮
        text = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        text = text.replace('[OK]', '<span style="color:#00ffc8;">[OK]</span>')
        text = text.replace('[ERROR]', '<span style="color:#ff4466;">[ERROR]</span>')
        text = text.replace('[WARN]', '<span style="color:#ffaa00;">[WARN]</span>')
        text = text.replace('[FAIL]', '<span style="color:#ff4466;">[FAIL]</span>')
        text = text.replace('[X]', '<span style="color:#ff4466;">[X]</span>')
        text = text.replace('[>>]', '<span style="color:#00ffc8;">[>>]</span>')

        html = f'<span style="color:#445566;">[{ts}]</span> {text}<br>'
        self.console_output.moveCursor(QTextCursor.MoveOperation.End)
        self.console_output.insertHtml(html)
        self.console_output.ensureCursorVisible()
        # 限制最大行数，防止内存溢出
        if self.console_output.document().blockCount() > 500:
            cursor = self.console_output.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.Start)
            cursor.movePosition(QTextCursor.MoveOperation.Down, QTextCursor.MoveMode.KeepAnchor, 100)
            cursor.removeSelectedText()

    def _select_video(self):
        """选择单个视频/音频文件（也支持多选加入队列）"""
        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "选择文件（可多选）",
            "",
            "媒体文件 (*.mp4 *.avi *.mkv *.mov *.flv *.wmv *.webm *.mp3 *.wav *.m4a *.flac);;"
            "视频文件 (*.mp4 *.avi *.mkv *.mov *.flv *.wmv *.webm);;"
            "音频文件 (*.mp3 *.wav *.m4a *.flac);;"
            "所有文件 (*.*)"
        )
        if file_paths:
            if len(file_paths) == 1:
                # 单文件：设为当前视频，直接可用
                self.current_video_path = file_paths[0]
                self.video_label.setText(f"[ {Path(file_paths[0]).name} ]")
                self.video_label.setStyleSheet("color: #00ffc8;")
                self.start_btn.setEnabled(True)
                self._update_status(f"已选择: {Path(file_paths[0]).name}")
            else:
                # 多文件：加入批量队列
                self._add_to_batch_queue(file_paths)

    def _add_to_batch_queue(self, file_paths: list[str]):
        """将文件路径添加到批量处理队列"""
        for fp in file_paths:
            if fp not in self.batch_queue:
                self.batch_queue.append(fp)
                item = QListWidgetItem(f"[ ] {Path(fp).name}")
                item.setToolTip(fp)
                self.queue_list.addItem(item)

        self.queue_list.setVisible(True)
        self.clear_queue_btn.setEnabled(True)
        self.start_btn.setEnabled(True)

        # 设置第一个视频为 current
        if self.batch_queue and not self.current_video_path:
            self.current_video_path = self.batch_queue[0]

        count = len(self.batch_queue)
        self.video_label.setText(f"[ 队列: {count} 个视频 ]")
        self.video_label.setStyleSheet("color: #00ffc8;")
        self._update_status(f"已添加 {len(file_paths)} 个视频到队列（共 {count} 个）")

    def _clear_batch_queue(self):
        """清空批量处理队列"""
        self.batch_queue.clear()
        self.batch_index = 0
        self.batch_results.clear()
        self._batch_running = False
        self.queue_list.clear()
        self.queue_list.setVisible(False)
        self.clear_queue_btn.setEnabled(False)
        self.current_video_path = None
        self.video_label.setText("尚未选择视频文件")
        self.video_label.setStyleSheet("color: #668899;")
        self.start_btn.setEnabled(False)
        self._update_status("队列已清空")

    def _update_queue_item(self, index: int, status: str, icon: str):
        """更新队列中某项的显示状态"""
        if index < self.queue_list.count():
            item = self.queue_list.item(index)
            name = Path(self.batch_queue[index]).name
            item.setText(f"{icon} {status} {name}")

    def _start_processing(self):
        """开始处理视频（支持单文件和批量队列）"""
        if not self.current_video_path and not self.batch_queue:
            QMessageBox.warning(self, "提示", "请先选择一个视频文件")
            return

        # 批量模式：从队列第一个开始
        if self.batch_queue:
            self._batch_running = True
            self.batch_index = 0
            self.batch_results.clear()
            self.current_video_path = self.batch_queue[0]
            # 更新队列项状态
            for i in range(self.queue_list.count()):
                self._update_queue_item(i, "", "[ ]")

        # 如果模型未加载，先后台加载模型（避免卡 UI）
        if self.whisper_model is None:
            self._load_model_then_process()
        else:
            self._run_processing()

    def _load_model_then_process(self):
        """后台加载模型，加载完成后自动开始处理"""
        config = load_config()
        model_size = config["whisper"]["model_size"]

        self._update_status(f"正在后台加载 Whisper 模型 ({model_size})...")
        self.device_label.setText("... 正在加载模型 ...")

        # 禁用按钮
        self.start_btn.setEnabled(False)
        self.select_btn.setEnabled(False)
        self.clear_queue_btn.setEnabled(False)
        self.re_summary_btn.setEnabled(False)

        # 显示进度
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.progress_label.setVisible(True)

        self.model_loader = ModelLoadWorker(model_size)
        self.model_loader.progress.connect(self._on_model_load_progress)
        self.model_loader.finished.connect(self._on_model_loaded)
        self.model_loader.error.connect(self._on_model_load_error)
        self.model_loader.start()

    def _on_model_load_progress(self, msg: str):
        """模型加载进度"""
        self._update_status(msg)
        self.progress_label.setText(msg)

    def _on_model_loaded(self, model, device_type: str, device_name: str):
        """模型加载完成，开始实际处理"""
        self.whisper_model = model
        self.last_device_info = f"DEVICE: {device_type.upper()} | {device_name}"
        self.device_label.setText(self.last_device_info)

        self._update_status(f"模型就绪 ({device_type.upper()})，开始处理视频...")

        # 继续执行视频处理
        self._run_processing()

    def _on_model_load_error(self, error_msg: str):
        """模型加载失败"""
        self._update_status("[ERROR] 模型加载失败")
        self.start_btn.setEnabled(True)
        self.select_btn.setEnabled(True)
        self.clear_queue_btn.setEnabled(bool(self.batch_queue))
        self.progress_bar.setVisible(False)
        self.progress_label.setVisible(False)
        self.device_label.setText("[ERROR] 模型加载失败")
        QMessageBox.critical(self, "模型加载失败", error_msg)

    def _run_processing(self):
        """执行实际的视频处理流程"""
        config = load_config()
        language = config["whisper"].get("language", "")
        if not language:
            language = None

        # 禁用按钮
        self.start_btn.setEnabled(False)
        self.select_btn.setEnabled(False)
        self.clear_queue_btn.setEnabled(False)
        self.re_summary_btn.setEnabled(False)

        # 显示进度
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.progress_label.setVisible(True)

        # 清空之前的显示
        self.text_display.clear()
        self.overall_text.clear()
        self.keypoints_text.clear()
        self.segments_text.clear()

        # 创建工作线程
        output_dir = config["output"]["dir"]
        self.worker = ProcessWorker(
            video_path=self.current_video_path,
            output_dir=output_dir,
            whisper_model=self.whisper_model,
            do_summarize=self.summarize_check.isChecked(),
            language=language,
        )
        self.worker.progress.connect(self._on_progress)
        self.worker.finished.connect(self._on_finished)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _on_progress(self, percent: int, message: str):
        """进度回调"""
        self.progress_bar.setValue(percent)
        # 批量模式下显示当前进度
        if self._batch_running and self.batch_queue:
            total = len(self.batch_queue)
            current = self.batch_index + 1
            name = Path(self.current_video_path).name if self.current_video_path else ""
            self._update_status(f"[{current}/{total}] {name} — {message}")
        else:
            self._update_status(message)

    def _on_finished(self, result: dict):
        """处理完成（单个视频）"""
        self.progress_bar.setValue(100)

        # 批量模式下更新队列状态
        if self._batch_running and self.batch_queue:
            self._update_queue_item(self.batch_index, "[OK]", "[OK]")
            self.batch_results.append(result)

            # 检查是否还有下一个
            self.batch_index += 1
            if self.batch_index < len(self.batch_queue):
                # 自动开始处理下一个视频
                self.current_video_path = self.batch_queue[self.batch_index]
                self._update_queue_item(self.batch_index, ">>", "[>>]")
                name = Path(self.current_video_path).name
                total = len(self.batch_queue)
                self.progress_label.setText(f"正在处理第 {self.batch_index + 1}/{total} 个: {name}")
                self._run_processing()
                return
            else:
                # 全部完成
                self._on_batch_all_finished()
                return

        # 单文件模式
        self._update_status("[OK] 处理完成")

        # 保存结果，以便后续重新生成总结
        self.last_full_text = result.get("full_text", "")
        self.last_timeline_text = result.get("timeline_text", "")
        self.last_srt_path = result.get("srt_path", "")
        self.last_detected_lang = result.get("language", None)

        # 显示转写文本
        self.text_display.setPlainText(result["full_text"])

        # 更新信息
        lang = result.get("language", "unknown")
        self.info_lang.setText(f"语言: {lang}")
        duration = result.get("duration", 0)
        mins = int(duration // 60)
        secs = int(duration % 60)
        self.info_duration.setText(f"时长: {mins}分{secs}秒")
        self.info_segments.setText(f"分段: {result.get('segments_count', 0)}")

        # 显示总结
        summaries = result.get("summaries")
        if summaries:
            self.overall_text.setMarkdown(summaries.get("overall", "无内容"))
            self.keypoints_text.setMarkdown(summaries.get("key_points", "无内容"))
            self.segments_text.setMarkdown(summaries.get("segments", "无内容"))
            self.re_summary_btn.setEnabled(True)
            self.translate_btn.setEnabled(True)
        else:
            no_summary = '(未启用 LLM 总结，可点击 [ 重新生成总结 ] 按钮生成)'
            self.overall_text.setPlainText(no_summary)
            self.keypoints_text.setPlainText(no_summary)
            self.segments_text.setPlainText(no_summary)
            self.re_summary_btn.setEnabled(True)
            self.translate_btn.setEnabled(True)

        # 恢复按钮
        self.start_btn.setEnabled(True)
        self.select_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.progress_label.setVisible(False)

        # 切换到结果页
        self.tab_widget.setCurrentIndex(0)

        # 弹出提示
        srt_path = result.get("srt_path", "")
        ass_path = result.get("ass_path", "")
        msg = f"处理完成\n\n字幕文件: {Path(srt_path).name}"
        if ass_path:
            msg += f"\n样式字幕: {Path(ass_path).name} (白字黑边，推荐使用)"
        msg += f"\n输出目录: {Path(srt_path).parent}"
        if not summaries:
            msg += "\n\n提示：可以点击 [ 重新生成总结 ] 按钮生成 AI 总结"
        QMessageBox.information(self, "处理完成", msg)

    def _on_batch_all_finished(self):
        """批量处理全部完成"""
        self._batch_running = False
        self._update_status(f"[OK] 批量处理完成 — {len(self.batch_results)}/{len(self.batch_queue)} 个成功")

        # 恢复按钮
        self.start_btn.setEnabled(True)
        self.select_btn.setEnabled(True)
        self.clear_queue_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.progress_label.setVisible(False)

        # 显示最后一个视频的结果
        if self.batch_results:
            last = self.batch_results[-1]
            self.last_full_text = last.get("full_text", "")
            self.last_timeline_text = last.get("timeline_text", "")
            self.last_srt_path = last.get("srt_path", "")
            self.last_detected_lang = last.get("language", None)
            self.text_display.setPlainText(
                f"=== 批量处理完成 ===\n\n"
                f"共处理 {len(self.batch_results)} 个视频\n"
                + "\n".join(f"  [OK] {Path(r['video_name']).name}" for r in self.batch_results)
                + f"\n\n=== 最后一个视频的转写文本 ===\n\n{last.get('full_text', '')}"
            )

        # 汇总报告
        total = len(self.batch_queue)
        success = len(self.batch_results)
        failed = total - success
        output_dir = Path(self.batch_results[0]["srt_path"]).parent if self.batch_results else ""

        msg = f"批量处理完成!\n\n成功: {success} 个\n失败: {failed} 个"
        if output_dir:
            msg += f"\n\n所有字幕文件已保存到:\n{output_dir}"
        QMessageBox.information(self, "批量处理完成", msg)

        self.tab_widget.setCurrentIndex(0)

    def _on_error(self, error_msg: str):
        """错误处理"""
        self._update_status("[ERROR] 处理失败")

        # 批量模式：标记失败，自动跳到下一个
        if self._batch_running and self.batch_queue:
            self._update_queue_item(self.batch_index, "[FAIL]", "[X]")
            video_name = Path(self.current_video_path).name if self.current_video_path else "未知"

            self.batch_index += 1
            if self.batch_index < len(self.batch_queue):
                # 跳过失败的，继续下一个
                self.current_video_path = self.batch_queue[self.batch_index]
                self._update_queue_item(self.batch_index, ">>", "[>>]")
                name = Path(self.current_video_path).name
                total = len(self.batch_queue)
                self.progress_label.setText(
                    f"正在处理第 {self.batch_index + 1}/{total} 个: {name}\n"
                    f"(上一个 {video_name} 失败: {error_msg[:80]}...)"
                )
                self._run_processing()
                return
            else:
                # 全部结束（最后一个失败了）
                self._on_batch_all_finished()
                return

        # 单文件模式
        self.start_btn.setEnabled(True)
        self.select_btn.setEnabled(True)
        self.re_summary_btn.setEnabled(bool(self.last_full_text))
        self.progress_bar.setVisible(False)
        self.progress_label.setVisible(False)

        QMessageBox.critical(
            self,
            "处理失败",
            f"处理视频时发生错误:\n\n{error_msg}"
        )

    def _copy_full_text(self):
        """复制全文"""
        text = self.text_display.toPlainText()
        if text:
            QApplication.clipboard().setText(text)
            self._update_status("[COPY] 全文已复制到剪贴板")

    def _save_text(self):
        """保存文本到文件"""
        text = self.text_display.toPlainText()
        if not text:
            QMessageBox.warning(self, "提示", "没有可保存的文本")
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存文本", "", "文本文件 (*.txt);;所有文件 (*.*)"
        )
        if file_path:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(text)
            self._update_status(f"[SAVE] 文本已保存: {Path(file_path).name}")

    def _open_output_dir(self):
        """打开输出目录"""
        import subprocess
        config = load_config()
        output_dir = Path(config["output"]["dir"])
        if output_dir.exists():
            subprocess.Popen(["explorer", str(output_dir)])
        else:
            QMessageBox.warning(self, "提示", f"输出目录不存在:\n{output_dir}")

    def _copy_all_summaries(self):
        """复制全部总结"""
        parts = []
        overall = self.overall_text.toPlainText()
        key_points = self.keypoints_text.toPlainText()
        segments = self.segments_text.toPlainText()

        if overall:
            parts.append("## 整体概括\n\n" + overall)
        if key_points:
            parts.append("## 核心要点\n\n" + key_points)
        if segments:
            parts.append("## 分段摘要\n\n" + segments)

        if parts:
            QApplication.clipboard().setText("\n\n".join(parts))
            self._update_status("[COPY] 全部总结已复制到剪贴板")

    def _re_generate_summary(self):
        """仅重新生成 LLM 总结（不重跑语音识别）"""
        if not self.last_full_text:
            QMessageBox.warning(self, "提示", "请先完成视频语音识别")
            return

        # 检查 LLM 配置
        config = load_config()
        if not config["llm"].get("api_key"):
            QMessageBox.warning(
                self, "未配置 LLM",
                "请先在 [ 设置 ] 页面配置 LLM API Key"
            )
            self.tab_widget.setCurrentIndex(1)
            return

        # 禁用按钮
        self.re_summary_btn.setEnabled(False)
        self.start_btn.setEnabled(False)

        # 显示进度
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.progress_label.setVisible(True)
        self._update_status("正在重新生成 AI 总结...")

        # 清空之前的总结
        self.overall_text.clear()
        self.keypoints_text.clear()
        self.segments_text.clear()

        self.summary_worker = SummaryWorker(
            full_text=self.last_full_text,
            timeline_text=self.last_timeline_text,
        )
        self.summary_worker.progress.connect(self._on_summary_progress)
        self.summary_worker.finished.connect(self._on_summary_finished)
        self.summary_worker.error.connect(self._on_summary_error)
        self.summary_worker.start()

    def _on_summary_progress(self, percent: int, message: str):
        """总结进度"""
        self.progress_bar.setValue(percent)
        self._update_status(message)

    def _on_summary_finished(self, summaries: dict):
        """总结生成完成"""
        self.progress_bar.setValue(100)
        self._update_status("[OK] 总结生成完成")

        self.overall_text.setMarkdown(summaries.get("overall", "无内容"))
        self.keypoints_text.setMarkdown(summaries.get("key_points", "无内容"))
        self.segments_text.setMarkdown(summaries.get("segments", "无内容"))

        self.re_summary_btn.setEnabled(True)
        self.start_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.progress_label.setVisible(False)
        self.tab_widget.setCurrentIndex(0)

    def _on_summary_error(self, error_msg: str):
        """总结失败"""
        self._update_status("[ERROR] 总结生成失败")
        self.re_summary_btn.setEnabled(True)
        self.start_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.progress_label.setVisible(False)
        QMessageBox.critical(self, "总结生成失败", error_msg)

    def closeEvent(self, event):
        """关闭窗口时确保线程停止"""
        self._batch_running = False  # 停止批量处理
        for w in [self.worker, self.model_loader, self.summary_worker,
                   self.translate_worker, self.download_worker, self.style_worker,
                   self.video_info_worker]:
            if w and w.isRunning():
                w.terminate()
                w.wait()
        event.accept()

    # ====== 字幕翻译功能 ======

    def _translate_subtitle(self):
        """翻译当前字幕文件"""
        if not self.last_srt_path:
            QMessageBox.warning(self, "提示", "请先完成视频语音识别，生成字幕文件")
            return

        if not Path(self.last_srt_path).exists():
            QMessageBox.warning(self, "提示", "字幕文件不存在，请重新处理视频")
            return

        # 检查 LLM 配置
        config = load_config()
        if not config["llm"].get("api_key"):
            QMessageBox.warning(
                self, "未配置 LLM",
                "字幕翻译需要 LLM API，请先在 [ 设置 ] 页面配置 API Key"
            )
            self.tab_widget.setCurrentIndex(1)
            return

        target_lang = self.translate_lang_combo.currentData()
        bilingual = self.translate_bilingual_check.isChecked()

        self.translate_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.progress_label.setVisible(True)
        self._update_status("正在翻译字幕...")

        output_dir = str(Path(self.last_srt_path).parent)
        self.translate_worker = TranslateWorker(
            srt_path=self.last_srt_path,
            target_lang=target_lang,
            output_dir=output_dir,
            bilingual=bilingual,
            source_lang=self.last_detected_lang,
        )
        self.translate_worker.progress.connect(self._on_translate_progress)
        self.translate_worker.finished.connect(self._on_translate_finished)
        self.translate_worker.error.connect(self._on_translate_error)
        self.translate_worker.start()

    def _on_translate_progress(self, pct: int, msg: str):
        self.progress_bar.setValue(pct)
        self._update_status(msg)

    def _on_translate_finished(self, output_path: str):
        self.progress_bar.setValue(100)
        self._update_status(f"[OK] 翻译完成: {Path(output_path).name}")
        self.translate_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.progress_label.setVisible(False)
        QMessageBox.information(
            self, "翻译完成",
            f"字幕翻译完成\n\n文件: {Path(output_path).name}\n路径: {output_path}"
        )

    def _on_translate_error(self, error_msg: str):
        self._update_status("[ERROR] 翻译失败")
        self.translate_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.progress_label.setVisible(False)
        QMessageBox.critical(self, "翻译失败", error_msg)

    # ====== 视频下载功能 ======

    def _create_download_tab(self) -> QWidget:
        """创建视频下载标签页"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(12)

        # URL 输入区
        url_group = QGroupBox("视频链接")
        url_layout = QVBoxLayout(url_group)

        url_input_layout = QHBoxLayout()
        self.download_url_input = QLineEdit()
        self.download_url_input.setPlaceholderText(
            "粘贴视频链接 (支持 B站 / YouTube / 抖音 / 直链 ...)"
        )
        url_input_layout.addWidget(self.download_url_input)

        self.detect_btn = QPushButton("[ 解析链接 ]")
        self.detect_btn.setMinimumWidth(100)
        self.detect_btn.clicked.connect(self._detect_video_url)
        url_input_layout.addWidget(self.detect_btn)

        url_layout.addLayout(url_input_layout)

        # 视频信息预览
        self.video_info_label = QLabel("")
        self.video_info_label.setStyleSheet(
            "color: #88aaaa; padding: 8px; border: 1px solid #0f3a4a; "
            "border-radius: 2px; background-color: #080e14;"
        )
        self.video_info_label.setMinimumHeight(60)
        url_layout.addWidget(self.video_info_label)

        layout.addWidget(url_group)

        # 下载选项
        options_group = QGroupBox("下载选项")
        options_layout = QHBoxLayout(options_group)

        options_layout.addWidget(QLabel("画质:"))

        self.format_combo = QComboBox()
        self.format_combo.addItem("自动（最佳可用）", "best")               # 默认 — 最兼容
        self.format_combo.addItem("1080p 高清", "best[height<=1080]/best")
        self.format_combo.addItem("720p 标清", "best[height<=720]/best")
        self.format_combo.addItem("480p 流畅", "best[height<=480]/best")
        self.format_combo.addItem("最高画质", "bestvideo+bestaudio/best")
        self.format_combo.addItem("仅音频", "bestaudio/best")
        options_layout.addWidget(self.format_combo)

        options_layout.addStretch()

        self.download_btn = QPushButton("[ 开始下载 ]")
        self.download_btn.setObjectName("btnPrimary")
        self.download_btn.setMinimumWidth(110)
        self.download_btn.clicked.connect(self._start_download)
        options_layout.addWidget(self.download_btn)

        layout.addWidget(options_group)

        # 下载列表（简单展示）
        list_group = QGroupBox("已下载视频")
        list_layout = QVBoxLayout(list_group)

        self.downloaded_list = QTextEdit()
        self.downloaded_list.setReadOnly(True)
        self.downloaded_list.setMaximumHeight(200)
        self.downloaded_list.setPlaceholderText("下载完成的视频将显示在这里...")
        list_layout.addWidget(self.downloaded_list)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        process_downloaded_btn = QPushButton("[ 处理已下载的视频 ]")
        process_downloaded_btn.setToolTip("将下载的视频添加到主处理队列")
        process_downloaded_btn.clicked.connect(self._process_downloaded)
        btn_row.addWidget(process_downloaded_btn)
        list_layout.addLayout(btn_row)

        layout.addWidget(list_group)

        # 下载进度
        self.download_progress_bar = QProgressBar()
        self.download_progress_bar.setVisible(False)
        layout.addWidget(self.download_progress_bar)

        self.download_progress_label = QLabel("")
        self.download_progress_label.setStyleSheet("color: #a0d0d0; font-size: 12px;")
        self.download_progress_label.setVisible(False)
        layout.addWidget(self.download_progress_label)

        layout.addStretch()
        return tab

    def _detect_video_url(self):
        """解析视频链接，获取预览信息"""
        url = self.download_url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "提示", "请输入视频链接")
            return

        from core.video_downloader import detect_platform

        platform = detect_platform(url)
        if platform is None:
            QMessageBox.warning(self, "不支持的链接", "无法识别该链接，请检查 URL 格式")
            return

        self.video_info_label.setText(f"正在解析... 平台: {platform}")

        self.video_info_worker = VideoInfoWorker(url)
        self.video_info_worker.finished.connect(self._on_video_info)
        self.video_info_worker.error.connect(self._on_video_info_error)
        self.video_info_worker.start()

    def _on_video_info(self, info: dict):
        """显示视频信息"""
        title = info.get("title", "未知")
        duration = info.get("duration", 0)
        uploader = info.get("uploader", "未知")
        platform = info.get("platform", "未知")

        mins = int(duration // 60) if duration else 0
        secs = int(duration % 60) if duration else 0

        self.video_info_label.setText(
            f"[VID] 标题: {title[:80]}\n"
            f"[DUR] 时长: {mins}分{secs}秒  |  [AUTHOR] 作者: {uploader}  |  [SRC] 来源: {platform}"
        )

    def _on_video_info_error(self, error_msg: str):
        self.video_info_label.setText(f"[ERROR] {error_msg}")

    def _start_download(self):
        """开始下载视频"""
        url = self.download_url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "提示", "请输入视频链接")
            return

        from core.video_downloader import detect_platform
        if detect_platform(url) is None:
            QMessageBox.warning(self, "不支持的链接", "无法识别该链接")
            return

        config = load_config()
        output_dir = config["download"]["output_dir"]

        self.download_btn.setEnabled(False)
        self.detect_btn.setEnabled(False)
        self.download_progress_bar.setVisible(True)
        self.download_progress_bar.setValue(0)
        self.download_progress_label.setVisible(True)
        self.download_progress_label.setText("正在连接...")

        self.download_worker = DownloadWorker(url, output_dir)
        self.download_worker.progress.connect(self._on_download_progress)
        self.download_worker.finished.connect(self._on_download_finished)
        self.download_worker.error.connect(self._on_download_error)
        self.download_worker.start()

    def _on_download_progress(self, pct: int, msg: str):
        self.download_progress_bar.setValue(pct)
        self.download_progress_label.setText(msg)

    def _on_download_finished(self, result: dict):
        self.download_progress_bar.setValue(100)
        self.download_progress_label.setText(f"下载完成: {result.get('title', '')}")

        self.download_btn.setEnabled(True)
        self.detect_btn.setEnabled(True)
        self.download_progress_bar.setVisible(False)
        self.download_progress_label.setVisible(False)

        # 添加到已下载列表
        file_path = result.get("file_path", "")
        title = result.get("title", "未知")
        current_text = self.downloaded_list.toPlainText()
        new_entry = f"[OK] {title}  ->  {Path(file_path).name if file_path else '未知'}"
        if current_text:
            self.downloaded_list.setPlainText(current_text + "\n" + new_entry)
        else:
            self.downloaded_list.setPlainText(new_entry)

        # 保存最近下载路径
        if file_path:
            self._last_downloaded_path = file_path

        QMessageBox.information(self, "下载完成", f"视频下载完成\n\n{title}")

    def _on_download_error(self, error_msg: str):
        self.download_btn.setEnabled(True)
        self.detect_btn.setEnabled(True)
        self.download_progress_bar.setVisible(False)
        self.download_progress_label.setVisible(False)
        QMessageBox.critical(self, "下载失败", error_msg)

    def _process_downloaded(self):
        """将下载的视频加入主处理流程"""
        if not hasattr(self, '_last_downloaded_path') or not self._last_downloaded_path:
            QMessageBox.warning(self, "提示", "请先下载一个视频")
            return

        if not Path(self._last_downloaded_path).exists():
            QMessageBox.warning(self, "提示", "下载的文件已不存在")
            return

        self.current_video_path = self._last_downloaded_path
        self.video_label.setText(f"[ {Path(self._last_downloaded_path).name} ]")
        self.video_label.setStyleSheet("color: #00ffc8;")
        self.start_btn.setEnabled(True)
        self._update_status(f"已选择下载的视频: {Path(self._last_downloaded_path).name}")
        self.tab_widget.setCurrentIndex(0)
        QMessageBox.information(
            self, "已就绪",
            f"视频已加载到处理页面，点击 [ 开始处理 ] 即可进行语音识别"
        )

    # ====== 字幕样式功能 ======

    def _create_style_tab(self) -> QWidget:
        """创建字幕样式标签页"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(12)

        # 预设主题
        theme_group = QGroupBox("预设主题")
        theme_layout = QHBoxLayout(theme_group)

        theme_layout.addWidget(QLabel("快速选择:"))

        self.theme_combo = QComboBox()
        self.theme_combo.blockSignals(True)  # 防止添加项时触发 _on_theme_changed（此时控件未就绪）
        self.theme_combo.addItem("默认白字黑边", "default")
        self.theme_combo.addItem("赛博朋克黄字紫边", "cyberpunk")
        self.theme_combo.addItem("动漫风格白字蓝边", "anime")
        self.theme_combo.addItem("极简半透明底", "minimal")
        self.theme_combo.addItem("大字无衬线", "large")
        self.theme_combo.addItem("自定义...", "custom")
        self.theme_combo.blockSignals(False)
        self.theme_combo.currentIndexChanged.connect(self._on_theme_changed)
        theme_layout.addWidget(self.theme_combo)

        theme_layout.addStretch()

        self.apply_theme_btn = QPushButton("[ 应用主题 ]")
        self.apply_theme_btn.clicked.connect(self._apply_theme)
        theme_layout.addWidget(self.apply_theme_btn)

        layout.addWidget(theme_group)

        # 自定义样式
        custom_group = QGroupBox("自定义样式")
        custom_layout = QVBoxLayout(custom_group)

        row1 = QHBoxLayout()
        row1.addWidget(QLabel("字体:"))
        self.style_font_combo = QComboBox()
        # 常用中文字体
        self.style_font_combo.addItems([
            "Microsoft YaHei", "SimHei", "SimSun", "FangSong", "KaiTi",
            "Arial", "Consolas", "Helvetica", "Times New Roman",
        ])
        self.style_font_combo.setEditable(True)
        row1.addWidget(self.style_font_combo, stretch=1)

        row1.addWidget(QLabel("字号:"))
        self.style_font_size = QComboBox()
        self.style_font_size.addItems([
            "24", "28", "32", "36", "40", "44", "48", "52", "56", "60", "64", "72"
        ])
        self.style_font_size.setCurrentText("48")
        row1.addWidget(self.style_font_size)

        row1.addWidget(QLabel("对齐:"))
        self.style_align_combo = QComboBox()
        self.style_align_combo.addItem("底部居中", 2)
        self.style_align_combo.addItem("底部左", 1)
        self.style_align_combo.addItem("底部右", 3)
        self.style_align_combo.addItem("顶部居中", 8)
        self.style_align_combo.addItem("居中", 5)
        row1.addWidget(self.style_align_combo)
        custom_layout.addLayout(row1)

        row2 = QHBoxLayout()
        row2.addWidget(QLabel("文字颜色:"))
        self.style_text_color_btn = QPushButton("")
        self.style_text_color_btn.setFixedSize(50, 20)
        self.style_text_color_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.style_text_color_btn.setToolTip("点击选择文字颜色")
        self.style_text_color_btn.setStyleSheet(
            "QPushButton { background-color: #FFFFFF; border: 1px solid #334455; border-radius: 2px; padding: 0px; min-height: 0px; }"
            "QPushButton:hover { border-color: #00ffc8; }"
        )
        self.style_text_color_btn.clicked.connect(lambda: self._pick_color("text"))
        row2.addWidget(self.style_text_color_btn)
        self.style_text_color_val = "#FFFFFF"
        row2.addSpacing(12)

        row2.addWidget(QLabel("描边颜色:"))
        self.style_outline_color_btn = QPushButton("")
        self.style_outline_color_btn.setFixedSize(50, 20)
        self.style_outline_color_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.style_outline_color_btn.setToolTip("点击选择描边颜色")
        self.style_outline_color_btn.setStyleSheet(
            "QPushButton { background-color: #000000; border: 1px solid #334455; border-radius: 2px; padding: 0px; min-height: 0px; }"
            "QPushButton:hover { border-color: #00ffc8; }"
        )
        self.style_outline_color_btn.clicked.connect(lambda: self._pick_color("outline"))
        row2.addWidget(self.style_outline_color_btn)
        self.style_outline_color_val = "#000000"
        row2.addSpacing(12)

        row2.addWidget(QLabel("描边宽:"))
        self.style_outline_spin = QComboBox()
        self.style_outline_spin.addItems(["0", "0.5", "1.0", "1.5", "2.0", "2.5", "3.0", "3.5", "4.0"])
        self.style_outline_spin.setCurrentText("2.5")
        self.style_outline_spin.setFixedWidth(62)
        row2.addWidget(self.style_outline_spin)

        row2.addWidget(QLabel("阴影宽:"))
        self.style_shadow_spin = QComboBox()
        self.style_shadow_spin.addItems(["0", "0.5", "1.0", "1.5", "2.0", "2.5", "3.0"])
        self.style_shadow_spin.setCurrentText("1.5")
        self.style_shadow_spin.setFixedWidth(62)
        row2.addWidget(self.style_shadow_spin)

        row2.addStretch()
        custom_layout.addLayout(row2)

        row3 = QHBoxLayout()
        row3.addWidget(QLabel("垂直边距:"))
        self.style_margin_spin = QComboBox()
        self.style_margin_spin.addItems(["20", "30", "40", "50", "60", "70", "80", "90", "100"])
        self.style_margin_spin.setCurrentText("60")
        self.style_margin_spin.setFixedWidth(70)
        row3.addWidget(self.style_margin_spin)

        row3.addWidget(QLabel("分辨率:"))
        self.style_res_combo = QComboBox()
        self.style_res_combo.addItem("1920×1080", "1920x1080")
        self.style_res_combo.addItem("1280×720", "1280x720")
        self.style_res_combo.addItem("3840×2160 (4K)", "3840x2160")
        self.style_res_combo.setFixedWidth(140)
        row3.addWidget(self.style_res_combo)
        row3.addStretch()
        custom_layout.addLayout(row3)

        layout.addWidget(custom_group)

        # 生成按钮
        gen_layout = QHBoxLayout()
        gen_layout.addStretch()

        self.style_srt_label = QLabel("未选择字幕")
        self.style_srt_label.setStyleSheet("color: #668899;")
        gen_layout.addWidget(self.style_srt_label)

        select_srt_btn = QPushButton("[ 选择字幕文件 ]")
        select_srt_btn.clicked.connect(self._select_srt_for_style)
        gen_layout.addWidget(select_srt_btn)

        self.generate_ass_btn = QPushButton("[ 生成 ASS 字幕 ]")
        self.generate_ass_btn.setObjectName("btnPrimary")
        self.generate_ass_btn.setMinimumWidth(140)
        self.generate_ass_btn.clicked.connect(self._generate_ass)
        self.generate_ass_btn.setEnabled(False)
        gen_layout.addWidget(self.generate_ass_btn)

        layout.addLayout(gen_layout)

        # 预览说明
        preview_group = QGroupBox("样式预览说明")
        preview_layout = QVBoxLayout(preview_group)
        preview_note = QLabel(
            "ASS 字幕支持: 自定义字体、颜色、描边、阴影、位置\n"
            "可在 PotPlayer / VLC / MPC-HC 等播放器中加载字幕文件预览效果"
        )
        preview_note.setStyleSheet("color: #669988; padding: 8px;")
        preview_layout.addWidget(preview_note)
        layout.addWidget(preview_group)

        # 进度
        self.style_progress_bar = QProgressBar()
        self.style_progress_bar.setVisible(False)
        layout.addWidget(self.style_progress_bar)

        self.style_progress_label = QLabel("")
        self.style_progress_label.setStyleSheet("color: #a0d0d0; font-size: 12px;")
        self.style_progress_label.setVisible(False)
        layout.addWidget(self.style_progress_label)

        layout.addStretch()
        return tab

    def _on_theme_changed(self, idx: int):
        """字幕预设主题切换时更新自定义控件"""
        theme = self.theme_combo.currentData()
        if theme == "custom":
            return

        try:
            from core.subtitle_styler import get_preset_themes
            themes = get_preset_themes()
            if theme in themes:
                t = themes[theme]
                self.style_font_combo.setCurrentText(t["font_name"])
                self.style_font_size.setCurrentText(str(t["font_size"]))
                self.style_outline_spin.setCurrentText(str(t["outline"]))
                self.style_shadow_spin.setCurrentText(str(t["shadow"]))
                self.style_margin_spin.setCurrentText(str(t["margin_v"]))
                # 更新对齐
                for i in range(self.style_align_combo.count()):
                    if self.style_align_combo.itemData(i) == t["alignment"]:
                        self.style_align_combo.setCurrentIndex(i)
                        break
        except Exception:
            import traceback
            traceback.print_exc()

    def _apply_theme(self):
        """应用字幕预设主题到自定义控件"""
        try:
            self._on_theme_changed(0)
        except Exception:
            import traceback
            traceback.print_exc()

    def _pick_color(self, target: str):
        """选择颜色"""
        from PyQt6.QtWidgets import QColorDialog
        from PyQt6.QtGui import QColor

        current = getattr(self, f"style_{target}_color_val", "#FFFFFF")
        color = QColorDialog.getColor(QColor(current), self, "选择颜色")
        if color.isValid():
            hex_color = color.name()
            setattr(self, f"style_{target}_color_val", hex_color)
            btn = getattr(self, f"style_{target}_color_btn", None)
            if btn:
                btn.setStyleSheet(
                    f"QPushButton {{ background-color: {hex_color}; border: 1px solid #334455; border-radius: 2px; padding: 0px; min-height: 0px; }}"
                    f"QPushButton:hover {{ border-color: #00ffc8; }}"
                )

    def _select_srt_for_style(self):
        """选择要转换样式的 SRT 文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择字幕文件", "",
            "字幕文件 (*.srt *.ass *.ssa);;所有文件 (*.*)"
        )
        if file_path:
            self._style_srt_path = file_path
            self.style_srt_label.setText(f"[ {Path(file_path).name} ]")
            self.style_srt_label.setStyleSheet("color: #00ffc8;")
            self.generate_ass_btn.setEnabled(True)

    def _generate_ass(self):
        """生成 ASS 字幕"""
        if not hasattr(self, '_style_srt_path') or not self._style_srt_path:
            QMessageBox.warning(self, "提示", "请先选择字幕文件")
            return

        from core.subtitle_styler import create_custom_style
        from config import load_config

        config = load_config()

        # 构建样式配置
        res_text = self.style_res_combo.currentText()
        res_parts = res_text.replace("×", "x").split("x")
        play_res_x = int(res_parts[0].strip()) if len(res_parts) >= 1 else 1920
        play_res_y = int(res_parts[1].strip().split(" ")[0]) if len(res_parts) >= 2 else 1080

        style_config = create_custom_style(
            font_name=self.style_font_combo.currentText(),
            font_size=int(self.style_font_size.currentText()),
            primary_color=self.style_text_color_val,
            outline_color=self.style_outline_color_val,
            outline_width=float(self.style_outline_spin.currentText()),
            shadow_width=float(self.style_shadow_spin.currentText()),
            alignment=self.style_align_combo.currentData(),
            margin_v=int(self.style_margin_spin.currentText()),
            play_res_x=play_res_x,
            play_res_y=play_res_y,
        )

        output_dir = str(Path(self._style_srt_path).parent)
        self.generate_ass_btn.setEnabled(False)
        self.style_progress_bar.setVisible(True)
        self.style_progress_bar.setValue(0)
        self.style_progress_label.setVisible(True)

        self.style_worker = SubtitleStyleWorker(
            srt_path=self._style_srt_path,
            output_dir=output_dir,
            style_config=style_config,
        )
        self.style_worker.progress.connect(self._on_style_progress)
        self.style_worker.finished.connect(self._on_style_finished)
        self.style_worker.error.connect(self._on_style_error)
        self.style_worker.start()

    def _on_style_progress(self, pct: int, msg: str):
        self.style_progress_bar.setValue(pct)
        self.style_progress_label.setText(msg)

    def _on_style_finished(self, output_path: str):
        self.style_progress_bar.setValue(100)
        self.style_progress_label.setText(f"生成完成: {Path(output_path).name}")
        self.generate_ass_btn.setEnabled(True)
        self.style_progress_bar.setVisible(False)
        self.style_progress_label.setVisible(False)
        QMessageBox.information(
            self, "生成完成",
            f"ASS 字幕已生成\n\n文件: {Path(output_path).name}\n路径: {output_path}\n\n"
            "可在 PotPlayer / VLC / MPC-HC 等播放器中加载预览"
        )

    def _on_style_error(self, error_msg: str):
        self.generate_ass_btn.setEnabled(True)
        self.style_progress_bar.setVisible(False)
        self.style_progress_label.setVisible(False)
        QMessageBox.critical(self, "生成失败", error_msg)


def run():
    """启动 GUI 应用"""
    import sys

    # ── Windows: 设置 AppUserModelID（必须在 QApplication 之前） ──
    # 否则任务栏图标会显示 Python 默认图标，而非自定义图标
    if sys.platform == 'win32':
        import ctypes
        app_id = 'VideoSpeechRecognition.SubtitleTool.1.0'
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)

    # 创建 QApplication 后才能用信号
    app = QApplication(sys.argv)

    # 根据配置应用初始主题
    config = load_config()
    theme_setting = config.get("appearance", {}).get("theme", "system")
    resolved = _resolve_theme(theme_setting)
    initial_style = STYLE_SHEET_LIGHT if resolved == "light" else STYLE_SHEET
    app.setStyleSheet(initial_style)

    # 设置应用图标
    icon_path = Path(_get_icon_path())
    app_icon = None
    if icon_path.exists():
        app_icon = QIcon(str(icon_path))
        app.setWindowIcon(app_icon)

    window = MainWindow()
    # 同时设置主窗口图标（双保险）
    if app_icon is not None:
        window.setWindowIcon(app_icon)

    # === 重定向 stdout/stderr 到控制台面板 ===
    redirector = ConsoleRedirector()
    redirector.text_written.connect(window._append_console)
    sys.stdout = redirector  # type: ignore
    sys.stderr = redirector  # type: ignore

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    run()
