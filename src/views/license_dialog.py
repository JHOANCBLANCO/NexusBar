from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QLineEdit, 
                             QPushButton, QMessageBox)
from PyQt6.QtCore import Qt
from src.utils.security import get_machine_id, verify_license, save_license

class LicenseDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Activación de Producto - Nexus Bar")
        self.setFixedSize(450, 350)
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowCloseButtonHint)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(20)
        layout.setContentsMargins(40, 40, 40, 40)

        # Title
        title = QLabel("Activación Requerida")
        title.setObjectName("Header")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 22px; font-weight: bold; color: #d4af37;")
        layout.addWidget(title)

        from PyQt6.QtGui import QGuiApplication

        # Machine ID Info
        machine_id = get_machine_id()
        
        # Container for ID and Copy button
        from PyQt6.QtWidgets import QHBoxLayout
        id_container = QHBoxLayout()
        
        lbl_info = QLabel(f"ID de Máquina:\n{machine_id}")
        lbl_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_info.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        lbl_info.setStyleSheet("background-color: #1e293b; padding: 10px; border-radius: 5px; font-family: monospace; font-size: 14px; color: white;")
        id_container.addWidget(lbl_info)
        
        btn_copy = QPushButton("Copiar")
        btn_copy.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_copy.setStyleSheet("background-color: #3b82f6; color: white; padding: 10px; border-radius: 5px; font-weight: bold;")
        btn_copy.clicked.connect(lambda: QGuiApplication.clipboard().setText(machine_id))
        id_container.addWidget(btn_copy)
        
        layout.addLayout(id_container)
        
        lbl_inst = QLabel("Por favor envíe este ID al administrador para recibir su llave de activación.")
        lbl_inst.setWordWrap(True)
        lbl_inst.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_inst.setStyleSheet("color: #94a3b8;")
        layout.addWidget(lbl_inst)

        # Key Input
        self.inp_key = QLineEdit()
        self.inp_key.setPlaceholderText("XXXX-XXXX-XXXX-XXXX")
        self.inp_key.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.inp_key.setStyleSheet("font-size: 16px; padding: 10px; letter-spacing: 2px;")
        layout.addWidget(self.inp_key)

        # Button
        btn_activate = QPushButton("ACTIVAR LICENCIA")
        btn_activate.setObjectName("SuccessButton")
        btn_activate.setFixedHeight(45)
        btn_activate.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_activate.clicked.connect(self.validate)
        layout.addWidget(btn_activate)

    def validate(self):
        key = self.inp_key.text().strip()
        if not key:
            QMessageBox.warning(self, "Error", "Ingrese una llave.")
            return

        if verify_license(key):
            save_license(key)
            QMessageBox.information(self, "Activado", "¡Licencia activada correctamente!\nBienvenido.")
            self.accept()
        else:
            QMessageBox.critical(self, "Error", "Llave inválida para esta máquina.")
