from PyQt6.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QLabel, QStackedWidget
from PyQt6.QtCore import Qt
from src.views.dashboard_view_qt import DashboardView
from src.views.table_view_qt import TableView
from src.views.inventory_view_qt import InventoryView
from src.views.user_view_qt import UserView
from src.views.expense_view_qt import ExpenseView
from src.views.report_view_qt import ReportView
from src.constants import ROLE_ADMIN, ROLE_ADMIN_ES

class MainView(QMainWindow):
    def __init__(self, current_user, logout_callback):
        super().__init__()
        self.current_user = current_user
        self.logout_callback = logout_callback
        self.views = {}
        
        self.setWindowTitle("Nexus Bar")
        self.resize(1280, 720)
        
        # Central Widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main Layout (Horizontal)
        self.main_layout = QHBoxLayout(central_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)
        
        self.setup_sidebar()
        self.setup_content_area()
        
        # Default
        self.show_view("Dashboard")
        
    def navigate_to(self, view_name, params=None):
        self.show_view(view_name, params)
        
    def setup_sidebar(self):
        # Sidebar Container
        self.sidebar = QWidget()
        self.sidebar.setFixedWidth(240)
        self.sidebar.setStyleSheet("background-color: #0f172a;")
        
        layout = QVBoxLayout(self.sidebar)
        layout.setContentsMargins(10, 40, 10, 20)
        layout.setSpacing(10)
        
        # Title
        title = QLabel("NEXUS BAR")
        title.setObjectName("Header")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        layout.addSpacing(30)
        
        # Navigation
        self.nav_buttons = {}
        
        # Dashboard Button
        self.add_nav_button(layout, "Dashboard", "📊")
        self.add_nav_button(layout, "Mesas", "🪑")
        self.add_nav_button(layout, "Inventario", "📦")
        self.add_nav_button(layout, "Gastos", "💸")
        
        if self.current_user['role'] in [ROLE_ADMIN, ROLE_ADMIN_ES]:
             self.add_nav_button(layout, "Reportes", "📈")
             self.add_nav_button(layout, "Usuarios", "👤")
            
        layout.addStretch()
        
        # User Info
        user_info = QLabel(f"{self.current_user['username']} ({self.current_user['role']})")
        user_info.setStyleSheet("color: #94a3b8; font-size: 12px;")
        user_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(user_info)

        # Logout
        btn_logout = QPushButton("Cerrar Sesión")
        btn_logout.setObjectName("DangerButton")
        btn_logout.clicked.connect(self.logout)
        layout.addWidget(btn_logout)
        
        self.main_layout.addWidget(self.sidebar)
        
    def add_nav_button(self, layout, text, icon):
        btn = QPushButton(f"  {icon}   {text}")
        btn.setObjectName("SidebarButton")
        btn.setCheckable(True)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.clicked.connect(lambda: self.show_view(text))
        layout.addWidget(btn)
        self.nav_buttons[text] = btn
        
    def setup_content_area(self):
        # Create a container for the right side (Header + Content)
        right_container = QWidget()
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(30, 30, 30, 30)
        right_layout.setSpacing(20)
        
        # Dynamic Page Title
        self.page_title = QLabel("Dashboard")
        self.page_title.setStyleSheet("font-size: 28px; font-weight: bold; color: #f1f5f9;")
        right_layout.addWidget(self.page_title)
        
        # Content Stack
        self.content_stack = QStackedWidget()
        right_layout.addWidget(self.content_stack)
        
        self.main_layout.addWidget(right_container)
        
    def show_view(self, name, params=None):
        # 1. Update Buttons State
        for btn_text, btn in self.nav_buttons.items():
            btn.setChecked(btn_text == name)
            
        # 2. Update Page Title
        self.page_title.setText(name)
            
        # 3. Get or Create View
        if name not in self.views:
            if name == "Dashboard":
                self.views[name] = DashboardView(self.current_user, nav_callback=self.navigate_to)
            elif name == "Mesas":
                self.views[name] = TableView(self.current_user)
            elif name == "Inventario":
                self.views[name] = InventoryView(self.current_user)
            elif name == "Gastos":
                self.views[name] = ExpenseView(self.current_user)
            elif name == "Reportes":
                self.views[name] = ReportView(self.current_user)
            elif name == "Usuarios":
                self.views[name] = UserView(self.current_user)
            else:
                lbl = QLabel(f"Sección {name} en construcción")
                lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                self.views[name] = lbl
                
            self.content_stack.addWidget(self.views[name])
            
        # 4. Switch
        widget = self.views[name]
        self.content_stack.setCurrentWidget(widget)
        
        if hasattr(widget, 'refresh'): widget.refresh()
        if hasattr(widget, 'refresh_zones'): widget.refresh_zones()
        
        # Apply params if any settings needed
        if params and hasattr(widget, 'params_filter') and 'filter' in params:
             widget.params_filter(params['filter'])
        
    def logout(self):
        self.close()
        self.logout_callback()
