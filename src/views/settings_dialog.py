from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QSpinBox, QPushButton, QMessageBox
from PyQt6.QtCore import Qt
from src.database.db import Database

class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Configuración")
        self.setFixedSize(350, 250)
        self.db = Database()
        self.setup_ui()
        self.load_settings()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(15)

        title = QLabel("⚙️ Configuración")
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: #d4af37; margin-bottom: 10px;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        lbl = QLabel("Alerta de Stock Bajo (Cantidad):")
        lbl.setStyleSheet("font-weight: bold; color: #cbd5e1;")
        layout.addWidget(lbl)

        self.spin_threshold = QSpinBox()
        self.spin_threshold.setRange(1, 1000)
        self.spin_threshold.setStyleSheet("""
            QSpinBox { padding: 8px; font-size: 16px; min-height: 30px; background: #1e293b; border: 1px solid #475569; border-radius: 6px; }
            QSpinBox:focus { border: 1px solid #d4af37; }
        """)
        layout.addWidget(self.spin_threshold)

        layout.addStretch()

        btn_save = QPushButton("GUARDAR")
        btn_save.setObjectName("SuccessButton")
        btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_save.setFixedHeight(45)
        btn_save.clicked.connect(self.save_settings)
        layout.addWidget(btn_save)

    def load_settings(self):
        val = self.db.get_setting("low_stock_threshold", "5")
        try:
            self.spin_threshold.setValue(int(val))
        except:
            self.spin_threshold.setValue(5)

    def save_settings(self):
        val = self.spin_threshold.value()
        self.db.set_setting("low_stock_threshold", val)
        QMessageBox.information(self, "Éxito", "Configuración guardada correctamente.")
        self.accept()
