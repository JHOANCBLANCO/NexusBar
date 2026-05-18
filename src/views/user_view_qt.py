from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, 
                             QLineEdit, QDialog, QMessageBox, QComboBox, 
                             QAbstractItemView)
from PyQt6.QtCore import Qt
from src.models.user import UserModel
from src.constants import ROLE_ADMIN, ROLE_ADMIN_ES, ROLE_USER

class UserView(QWidget):
    def __init__(self, current_user):
        super().__init__()
        self.current_user = current_user
        self.user_model = UserModel()
        self.setup_ui()
        self.load_users()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)

        # Header
        header_layout = QHBoxLayout()
        title = QLabel("Gestión de Usuarios")
        title.setObjectName("Header")
        header_layout.addWidget(title)
        
        header_layout.addStretch()
        
        # Add Button
        btn_add = QPushButton("+ Nuevo Usuario")
        btn_add.setObjectName("SuccessButton")
        btn_add.clicked.connect(self.open_add_dialog)
        header_layout.addWidget(btn_add)
        
        layout.addLayout(header_layout)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["Usuario", "Rol", "Acciones"])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        
        # Column Resizing
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch) # Username stretches
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(2, 160)
        
        layout.addWidget(self.table)
        
        self.table.setStyleSheet("QTableWidget::item { padding: 5px; }")

    def load_users(self):
        self.all_users = self.user_model.get_all_users()
        self.table.setRowCount(0)
        
        row = 0
        for u in self.all_users:
            # Hide specific "admin" and "soporte" users
            if u['username'].lower() in ['admin', 'soporte']:
                continue

            
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(u['username']))
            self.table.setItem(row, 1, QTableWidgetItem(u['role']))
            
            # Actions
            container = QWidget()
            h_box = QHBoxLayout(container)
            h_box.setContentsMargins(5, 5, 5, 5)
            h_box.setSpacing(5)
            h_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
            
            # Edit Role
            btn_role = QPushButton("👤")
            btn_role.setToolTip("Cambiar Rol")
            btn_role.setFixedSize(40, 35)
            btn_role.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_role.setStyleSheet("background-color: #3498db; color: white; border-radius: 6px; font-weight: bold; font-size: 14px;")
            btn_role.clicked.connect(lambda checked, uid=u['id'], r=u['role']: self.change_role(uid, r))
            h_box.addWidget(btn_role)

            # Reset Password
            btn_pass = QPushButton("🔑")
            btn_pass.setToolTip("Cambiar Contraseña")
            btn_pass.setFixedSize(40, 35)
            btn_pass.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_pass.setStyleSheet("background-color: #f1c40f; color: black; border-radius: 6px; font-weight: bold; font-size: 14px;")
            btn_pass.clicked.connect(lambda checked, uid=u['id']: self.reset_password(uid))
            h_box.addWidget(btn_pass)
            
            # Delete
            btn_del = QPushButton("🗑️")
            btn_del.setToolTip("Eliminar")
            btn_del.setFixedSize(40, 35)
            btn_del.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_del.setStyleSheet("background-color: #ef4444; color: white; border-radius: 6px; font-weight: bold; font-size: 14px;")
            btn_del.clicked.connect(lambda checked, uid=u['id']: self.delete_user(uid))
            
            # Protect Self and Main Admin
            if u['id'] == self.current_user['id']:
                btn_del.setEnabled(False)
                btn_role.setEnabled(False)
                btn_del.setStyleSheet("background-color: #475569; color: #94a3b8; border-radius: 6px;")
                btn_role.setStyleSheet("background-color: #475569; color: #94a3b8; border-radius: 6px;")
            
            h_box.addWidget(btn_del)
            
            self.table.setCellWidget(row, 2, container)
            self.table.setRowHeight(row, 50)
            row += 1

    def open_add_dialog(self):
        dialog = UserDialog(self)
        if dialog.exec():
            data = dialog.get_data()
            if self.user_model.create_user(data['username'], data['password'], data['role']):
                self.load_users()
                QMessageBox.information(self, "Éxito", "Usuario creado correctamente")
            else:
                QMessageBox.critical(self, "Error", "No se pudo crear el usuario (¿Nombre duplicado?)")

    def change_role(self, user_id, current_role):
        # Support both Spanish and English Admin roles for backwards compatibility
        is_admin = current_role in [ROLE_ADMIN, ROLE_ADMIN_ES]
        # If currently admin (any lang), switch to User. Else make Admin (Spanish).
        new_role = ROLE_USER if is_admin else ROLE_ADMIN_ES
        msg = QMessageBox(self)
        msg.setWindowTitle("Cambiar Rol")
        msg.setText(f"¿Cambiar rol de {current_role} a {new_role}?")
        msg.setIcon(QMessageBox.Icon.Question)
        btn_si = msg.addButton("Sí", QMessageBox.ButtonRole.YesRole)
        msg.addButton("Cancelar", QMessageBox.ButtonRole.NoRole)
        msg.exec()
        
        if msg.clickedButton() == btn_si:
            self.user_model.update_role(user_id, new_role)
            self.load_users()

    def reset_password(self, user_id):
        dialog = PasswordDialog(self)
        if dialog.exec():
            new_pass = dialog.get_password()
            if self.user_model.update_password(user_id, new_pass):
                QMessageBox.information(self, "Éxito", "Contraseña actualizada")
            else:
                QMessageBox.critical(self, "Error", "No se pudo actualizar la contraseña")

    def delete_user(self, user_id):
        msg = QMessageBox(self)
        msg.setWindowTitle("Confirmar")
        msg.setText("¿Eliminar este usuario?")
        msg.setIcon(QMessageBox.Icon.Question)
        btn_si = msg.addButton("Sí", QMessageBox.ButtonRole.YesRole)
        msg.addButton("No", QMessageBox.ButtonRole.NoRole)
        msg.setStyleSheet("background-color: #1e293b; color: white; QPushButton { padding: 5px 15px; }")
        btn_si.setStyleSheet("background-color: #ef4444; color: white;")
        msg.exec()
        
        if msg.clickedButton() == btn_si:
            self.user_model.delete_user(user_id)
            self.load_users()

class UserDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Nuevo Usuario")
        self.setFixedSize(400, 500)
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(20)
        
        # Header
        title = QLabel("👤 Nuevo Usuario")
        title.setStyleSheet("font-size: 22px; font-weight: bold; color: #d4af37; margin-bottom: 20px;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        form_layout = QVBoxLayout()
        form_layout.setSpacing(15)
        
        # User
        lbl_user = QLabel("Nombre de Usuario")
        lbl_user.setStyleSheet("font-weight: bold; color: #cbd5e1;")
        self.inp_user = QLineEdit()
        self.inp_user.setPlaceholderText("Ej: juan.perez")
        form_layout.addWidget(lbl_user)
        form_layout.addWidget(self.inp_user)
        
        # Pass
        lbl_pass = QLabel("Contraseña")
        lbl_pass.setStyleSheet("font-weight: bold; color: #cbd5e1;")
        self.inp_pass = QLineEdit()
        self.inp_pass.setPlaceholderText("••••••••")
        self.inp_pass.setEchoMode(QLineEdit.EchoMode.Password)
        form_layout.addWidget(lbl_pass)
        form_layout.addWidget(self.inp_pass)
        
        # Role
        lbl_role = QLabel("Rol de Acceso")
        lbl_role.setStyleSheet("font-weight: bold; color: #cbd5e1;")
        self.cmb_role = QComboBox()
        self.cmb_role.addItems([ROLE_USER, ROLE_ADMIN_ES])
        self.cmb_role.setStyleSheet("""
             QComboBox { padding: 10px; font-size: 14px; background: #1e293b; border: 1px solid #475569; border-radius: 6px; }
             QComboBox::drop-down { border: none; }
        """)
        form_layout.addWidget(lbl_role)
        form_layout.addWidget(self.cmb_role)
        
        layout.addLayout(form_layout)
        layout.addStretch()
        
        btn = QPushButton("CREAR USUARIO")
        btn.setObjectName("SuccessButton")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFixedHeight(50)
        btn.setStyleSheet("font-size: 16px; font-weight: bold; border-radius: 8px;")
        btn.clicked.connect(self.accept)
        layout.addWidget(btn)
        
    def get_data(self):
        return {
            'username': self.inp_user.text().strip(),
            'password': self.inp_pass.text().strip(),
            'role': self.cmb_role.currentText()
        }

class PasswordDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Cambiar Contraseña")
        self.setFixedSize(350, 250)
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)
        
        title = QLabel("🔑 Nueva Contraseña")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #f1c40f; margin-bottom: 10px;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        self.inp_pass = QLineEdit()
        self.inp_pass.setPlaceholderText("Escribe la nueva clave...")
        self.inp_pass.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.inp_pass)
        
        layout.addStretch()
        
        btn = QPushButton("ACTUALIZAR")
        btn.setObjectName("SuccessButton")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFixedHeight(45)
        btn.setStyleSheet("font-weight: bold; border-radius: 6px;")
        btn.clicked.connect(self.accept)
        layout.addWidget(btn)

    def get_password(self):
        return self.inp_pass.text().strip()
