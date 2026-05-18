from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QMessageBox, QFrame, QDialog
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap, QIcon
from src.models.user import UserModel
from src.views.main_view_qt import MainView
from src.constants import ROLE_ADMIN

class LoginView(QWidget):
    def __init__(self):
        super().__init__()
        self.user_model = UserModel()
        self.setWindowTitle("Login - Nexus Bar")
        self.resize(400, 500)
        self.setFixedSize(400, 500)
        
        # Center UI
        self.setup_ui()

    def setup_ui(self):
        # Layout principal
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(20)
        self.setLayout(layout)

        # Container Card
        card = QFrame()
        card.setObjectName("Card")
        card.setFixedSize(350, 480) # Increased height for images
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(30, 30, 30, 30)
        card_layout.setSpacing(15)

        # 1. Rocket Image (Top)
        # Assuming asset path: assets/cohete.png
        # We need to construct path relative to this file or main
        # But we are in src/views, assets is in ../../assets
        from pathlib import Path
        assets_path = Path(__file__).parent.parent.parent / "assets"
        
        # Rocket
        rocket_label = QLabel()
        rocket_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # Force transparency
        rocket_label.setStyleSheet("background: transparent; border: none;")
        
        rocket_pix = QPixmap(str(assets_path / "cohete.png"))
        if not rocket_pix.isNull():
             # Aumentado un poco el tamaño ya que es el único logo ahora (80x80)
             rocket_label.setPixmap(rocket_pix.scaled(80, 80, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        card_layout.addWidget(rocket_label)

        title = QLabel("NEXUS BAR")
        title.setObjectName("Header")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("background: transparent; color: #d4af37; font-size: 24px; font-weight: bold;")
        card_layout.addWidget(title)

        subtitle = QLabel("Iniciar Sesión")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("background: transparent; color: #94a3b8; font-size: 14px;")
        card_layout.addWidget(subtitle)

        # Inputs
        self.entry_user = QLineEdit()
        self.entry_user.setPlaceholderText("Usuario")
        self.entry_user.setFixedHeight(40)
        card_layout.addWidget(self.entry_user)


        
        # Password Input with integrated toggle
        self.entry_pass = QLineEdit()
        self.entry_pass.setPlaceholderText("Contraseña")
        self.entry_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.entry_pass.setFixedHeight(40)
        self.entry_pass.returnPressed.connect(self.login)
        self.entry_pass.setStyleSheet("padding-right: 30px;") # Space for icon

        # Prepare icons for toggle
        self.icon_eye_closed = QIcon(str(assets_path / "eye_closed.png"))
        self.icon_eye_open = QIcon(str(assets_path / "eye_open.png"))

        self.action_eye = self.entry_pass.addAction(self.icon_eye_closed, QLineEdit.ActionPosition.TrailingPosition)
        self.action_eye.triggered.connect(self.toggle_password)
        
        card_layout.addWidget(self.entry_pass)

        # Button
        btn_login = QPushButton("Ingresar")
        btn_login.setObjectName("PrimaryButton")
        btn_login.setFixedHeight(45)
        btn_login.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_login.clicked.connect(self.login)
        card_layout.addWidget(btn_login)
        
        # Add Stretch to push content
        card_layout.addStretch()

        layout.addWidget(card)

    def login(self):
        username = self.entry_user.text().strip()
        password = self.entry_pass.text().strip()

        if not username or not password:
            QMessageBox.warning(self, "Error", "Por favor llene todos los campos")
            return

        user = self.user_model.validate_login(username, password)
        if user:
            # CHECK TEMP ADMIN
            if user['username'] == 'admin':
                # Double check usage of default 'admin' password logic (which is valid here since they logged in)
                # We enforce creating a REAL admin now.
                self.prompt_setup_admin(user['id'])
                return
                
            # Open Main View
            self.main_view = MainView(user, self.logout_callback)
            self.main_view.show()
            self.close()
        else:
            QMessageBox.critical(self, "Error", "Credenciales inválidas")

    def prompt_setup_admin(self, temp_admin_id):
        dialog = SetupAdminDialog(self)
        if dialog.exec():
            data = dialog.get_data()
            new_user = data['username']
            new_pass = data['password']
            
            # 1. Create New Real Admin
            if self.user_model.create_user(new_user, new_pass, ROLE_ADMIN):
                # 2. Get the new user object to login
                new_user_obj = self.user_model.validate_login(new_user, new_pass)
                
                # 3. Delete the temp 'admin' user
                self.user_model.delete_user(temp_admin_id)
                QMessageBox.information(self, "Configuración Exitosa", f"Administrador '{new_user}' creado.\nEl usuario 'admin' temporal ha sido eliminado.")
                
                # 4. Login with new user
                self.main_view = MainView(new_user_obj, self.logout_callback)
                self.main_view.show()
                self.close()
            else:
                QMessageBox.critical(self, "Error", "No se pudo crear el administrador. Intente otro nombre.")
        else:
            QMessageBox.warning(self, "Aviso", "Debe configurar un administrador real para continuar.")

    def toggle_password(self):
        if self.entry_pass.echoMode() == QLineEdit.EchoMode.Password:
            self.entry_pass.setEchoMode(QLineEdit.EchoMode.Normal)
            self.action_eye.setIcon(self.icon_eye_open)
        else:
            self.entry_pass.setEchoMode(QLineEdit.EchoMode.Password)
            self.action_eye.setIcon(self.icon_eye_closed)

    def logout_callback(self):
        # Al cerrar sesión, abrir login de nuevo
        self.close()
        self.__init__()
        self.show()

class SetupAdminDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Configuración Inicial")
        self.setFixedSize(400, 350)
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)
        
        title = QLabel("🛡️ Crear Administrador")
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: #d4af37;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        info = QLabel("Estás usando el acceso temporal. Crea tu usuario administrador personal para continuar.")
        info.setWordWrap(True)
        info.setStyleSheet("color: #cbd5e1; font-size: 13px;")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(info)
        
        self.inp_user = QLineEdit()
        self.inp_user.setPlaceholderText("Nuevo Usuario (Ej: Gerente)")
        
        self.inp_pass = QLineEdit()
        self.inp_pass.setPlaceholderText("Nueva Contraseña")
        self.inp_pass.setEchoMode(QLineEdit.EchoMode.Password)
        
        layout.addWidget(self.inp_user)
        layout.addWidget(self.inp_pass)
        
        btn = QPushButton("CREAR Y ACCEDER")
        btn.setObjectName("SuccessButton")
        btn.setFixedHeight(45)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.clicked.connect(self.accept)
        layout.addWidget(btn)
        
    def get_data(self):
        return {
            'username': self.inp_user.text().strip(),
            'password': self.inp_pass.text().strip()
        }
