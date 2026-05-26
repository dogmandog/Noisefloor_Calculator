import sys
import os
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QPushButton, QLabel, QFileDialog,
                             QLineEdit, QMessageBox, QFrame, QComboBox, QStyle)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QDragEnterEvent, QDropEvent, QIcon

# ==========================================
# 軟體維護資訊定義
# ==========================================
VERSION = "v1.0.3"
APP_NAME = "Noise Floor Calculator"

# --- 核心分析函式匯入 ---
try:
    from src.converted_code import run_analysis
except ImportError:
    def run_analysis(*args, **kwargs):
        return "錯誤: 找不到分析模組", None

class AnalysisWorker(QThread):
    finished = pyqtSignal(str)
    def __init__(self, file_path, f_low, f_high, input_unit):
        super().__init__()
        self.file_path, self.f_low, self.f_high, self.input_unit = file_path, f_low, f_high, input_unit
    def run(self):
        try:
            result_text, *_ = run_analysis(self.file_path, f_low=self.f_low, f_high=self.f_high, input_unit=self.input_unit)
            self.finished.emit(result_text)
        except Exception as e:
            self.finished.emit(f"發生錯誤: {str(e)}")

class DropArea(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setText("請拖曳 .xlsx 或 .txt 檔至此")
        self.setStyleSheet("""
            QLabel {
                border: 2px dashed #999999;
                border-radius: 12px;
                padding: 30px;
                background-color: #F8F9FA;
                color: #333333;
                font-size: 14px;
                font-weight: bold;
            }
        """)
        self.setAcceptDrops(True)
        self.file_path = None

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls(): event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        urls = event.mimeData().urls()
        if urls and urls[0].toLocalFile().lower().endswith(('.xlsx', '.txt')):
            self.file_path = urls[0].toLocalFile()
            self.setText(f"已選擇檔案:\n{os.path.basename(self.file_path)}")
            event.acceptProposedAction()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.initUI()

    def initUI(self):
        self.setWindowTitle(f"Noisefloor Calculator {VERSION}")
        self.setGeometry(100, 100, 500, 650)

        self.setWindowIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon))

        # --- 強制高對比樣式設定 ---
        self.setStyleSheet("""
            QMainWindow { background-color: #FFFFFF; }

            /* 所有標籤文字強制黑色 */
            QLabel { color: #000000; font-family: 'Segoe UI', Arial; }

            /* 輸入框：深色邊框、淺灰背景、黑色粗體字 */
            QLineEdit {
                background-color: #EEEEEE;
                color: #000000;
                border: 2px solid #555555;
                padding: 8px;
                border-radius: 6px;
                font-size: 14px;
                font-weight: bold;
            }
            QLineEdit:focus {
                background-color: #FFFFFF;
                border: 2px solid #FF6B00;
            }

            /* 下拉選單：深色邊框、黑色粗體字 */
            QComboBox {
                background-color: #EEEEEE;
                color: #000000;
                border: 2px solid #555555;
                padding: 8px;
                border-radius: 6px;
                font-size: 14px;
                font-weight: bold;
            }
            QComboBox QAbstractItemView {
                background-color: #FFFFFF;
                color: #000000;
                selection-background-color: #FF6B00;
                selection-color: #FFFFFF;
            }
        """)

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout()
        self.layout.setContentsMargins(30, 20, 30, 30)

        # 1. 拖曳區
        self.drop_area = DropArea()
        self.layout.addWidget(self.drop_area)

        # 2. 瀏覽按鈕
        self.browse_button = QPushButton("或是手動選取檔案")
        self.browse_button.setFixedHeight(35)
        self.browse_button.setStyleSheet("QPushButton { background-color: #F0F0F0; color: #333; border: 1px solid #999; border-radius: 4px; }")
        self.browse_button.clicked.connect(self.browse_file)
        self.layout.addWidget(self.browse_button)

        # 3. 參數區域
        settings_box = QFrame()
        settings_box.setStyleSheet("background-color: #F9F9F9; border: 1px solid #CCC; border-radius: 10px;")
        settings_layout = QVBoxLayout(settings_box)

        # 單位
        unit_layout = QHBoxLayout()
        unit_label = QLabel("Noise 單位：")
        unit_label.setStyleSheet("font-weight: bold; color: #000;")
        unit_layout.addWidget(unit_label)
        self.unit_combo = QComboBox()
        self.unit_combo.addItems(["dBV", "dBV/√Hz"])
        self.unit_combo.setFixedWidth(150)
        unit_layout.addWidget(self.unit_combo)
        unit_layout.addStretch()
        settings_layout.addLayout(unit_layout)

        # 頻率
        freq_layout = QHBoxLayout()
        freq_label = QLabel("頻寬範圍：")
        freq_label.setStyleSheet("font-weight: bold; color: #000;")
        freq_layout.addWidget(freq_label)
        self.f_low_input = QLineEdit("100")
        self.f_high_input = QLineEdit("4000")
        self.f_low_input.setFixedWidth(80)
        self.f_high_input.setFixedWidth(80)
        freq_layout.addWidget(self.f_low_input)
        freq_layout.addWidget(QLabel("~"))
        freq_layout.addWidget(self.f_high_input)
        freq_layout.addWidget(QLabel("Hz"))
        freq_layout.addStretch()
        settings_layout.addLayout(freq_layout)

        self.layout.addWidget(settings_box)

        # 4. 計算按鈕
        self.calculate_button = QPushButton("開始計算 A-weighted Noise Floor")
        self.calculate_button.setFixedHeight(50)
        self.calculate_button.setStyleSheet("QPushButton { background-color: #FF6B00; color: white; font-weight: bold; border-radius: 8px; font-size: 15px; }")
        self.calculate_button.clicked.connect(self.start_analysis)
        self.layout.addWidget(self.calculate_button)

        # 5. 結果顯示
        self.result_label = QLabel("結果: 尚未計算")
        self.result_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.result_label.setStyleSheet("QLabel { font-size: 18px; font-weight: bold; color: #E65C00; background-color: #FFF9F5; border: 1px solid #FFE4D3; border-radius: 8px; padding: 15px; }")
        self.layout.addWidget(self.result_label)

        self.central_widget.setLayout(self.layout)

    def browse_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "選擇檔案", "", "Data Files (*.xlsx *.txt)")
        if path:
            self.drop_area.file_path = path
            self.drop_area.setText(f"已選擇檔案:\n{os.path.basename(path)}")

    def start_analysis(self):
        if not self.drop_area.file_path:
            QMessageBox.warning(self, "提醒", "請先提供數據檔案！")
            return
        try:
            f_l, f_h = float(self.f_low_input.text()), float(self.f_high_input.text())
        except:
            QMessageBox.warning(self, "錯誤", "請輸入數字。")
            return
        self.calculate_button.setEnabled(False)
        self.result_label.setText("分析中...")
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        self.worker = AnalysisWorker(self.drop_area.file_path, f_l, f_h, self.unit_combo.currentText())
        self.worker.finished.connect(self.on_finished)
        self.worker.start()

    def on_finished(self, result):
        QApplication.restoreOverrideCursor()
        self.calculate_button.setEnabled(True)
        self.result_label.setText(f"最終結果:\n{result}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
