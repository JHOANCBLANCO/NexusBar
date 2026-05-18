from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QScrollArea, QGridLayout, QMessageBox, QDialog, QLineEdit)
from PyQt6.QtCore import Qt
from src.models.zone import ZoneModel
from src.models.order import OrderModel
from src.utils import format_cop
from src.constants import ROLE_ADMIN, ROLE_ADMIN_ES, ZONE_TYPE_TABLE
# Import OrderViewQt later or inside method to avoid circular imports, 
# but here it is fine if main_qt imports us first.
# Actually, to be safe, let's import inside the method or use type checking imports.
# For now, top level import is usually fine in Python if structure is correct, 
# but let's put it at local scope in 'open_zone' to be 100% safe against circular dep with MainView if any.

class TableView(QWidget):
    def __init__(self, current_user, parent=None):
        super().__init__(parent)
        self.current_user = current_user
        self.zone_model = ZoneModel()
        self.order_model = OrderModel()
        
        self.table_buttons = {} # Cache de widgets
        self.delete_mode = False
        
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30,30,30,30)
        layout.setSpacing(20)
        
        # Header
        header_layout = QHBoxLayout()
        title = QLabel("Gestión de Mesas")
        title.setObjectName("Header")
        header_layout.addWidget(title)
        
        header_layout.addStretch()
        
        btn_refresh = QPushButton("🔄 Actualizar")
        btn_refresh.clicked.connect(self.refresh_zones)
        header_layout.addWidget(btn_refresh)
        
        if self.current_user['role'] in [ROLE_ADMIN, ROLE_ADMIN_ES]:
            btn_add = QPushButton("+ Mesa")
            btn_add.setObjectName("SuccessButton")
            btn_add.clicked.connect(self.add_zone_popup)
            header_layout.addWidget(btn_add)
            
            self.btn_delete = QPushButton("Eliminar")
            self.btn_delete.setObjectName("DangerButton")
            self.btn_delete.clicked.connect(self.toggle_delete_mode)
            header_layout.addWidget(self.btn_delete)
            
        layout.addLayout(header_layout)
        
        # Scroll Area for Grid
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background: transparent; border: none;")
        
        self.grid_container = QWidget()
        scroll.setWidget(self.grid_container)
        
        self.grid_layout = QGridLayout(self.grid_container)
        self.grid_layout.setSpacing(25)
        self.grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        layout.addWidget(scroll)
        
        # Initial Load
        self.refresh_zones()

    def refresh_zones(self):
        # 1. Fetch Data
        zones = self.zone_model.get_all_zones()
        active_orders = self.order_model.get_all_active_orders()
        
        # Calculate dynamic columns based on width
        available_width = self.grid_container.width()
        if available_width <= 0: available_width = 1000 
        
        cols = max(1, available_width // 280) 
        self.current_cols = cols

        seen_zone_ids = set()

        for i, zone in enumerate(zones):
            r, c = divmod(i, cols)
            
            zone_id = zone['id']
            seen_zone_ids.add(zone_id)
            active_order = active_orders.get(zone_id)
            is_busy = active_order is not None
            
            if self.delete_mode:
                color = "#475569"
                text = f"{zone['name']}\n🗑️ ELIMINAR"
            else:
                color = "#c0392b" if is_busy else "#27ae60"
                
                total = 0
                if is_busy:
                    if 'calculated_total' in active_order.keys():
                        total = active_order['calculated_total']
                    
                    if total == 0 and 'total' in active_order.keys():
                        total = active_order['total'] # Fallback

                state = f"OCUPADA\n{format_cop(total)}" if is_busy else "LIBRE"
                text = f"{zone['name']}\n{state}"
                
            # Reuse or Create Button
            if zone_id in self.table_buttons:
                btn = self.table_buttons[zone_id]
                try: btn.clicked.disconnect() 
                except TypeError: pass
            else:
                btn = QPushButton()
                btn.setCheckable(False)
                btn.setMinimumHeight(140)
                btn.setCursor(Qt.CursorShape.PointingHandCursor)
                self.table_buttons[zone_id] = btn
                
            # Update grid position if changed
            self.grid_layout.addWidget(btn, r, c)
            
            btn.setText(text)
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {color};
                    color: white;
                    border-radius: 15px;
                    font-size: 16px;
                    font-weight: bold;
                    text-align: center;
                }}
                QPushButton:hover {{
                    background-color: {self._lighten_color(color)};
                    border: 2px solid white;
                }}
            """)
            
            if self.delete_mode:
                btn.clicked.connect(lambda checked, z=zone_id: self.delete_zone(z))
            else:
                btn.clicked.connect(lambda checked, z=zone: self.open_zone(z))

        # Cleanup deleted zones
        for z_id in list(self.table_buttons.keys()):
            if z_id not in seen_zone_ids:
                btn = self.table_buttons.pop(z_id)
                self.grid_layout.removeWidget(btn)
                btn.deleteLater()

    def resizeEvent(self, event):
        available_width = self.grid_container.width()
        new_cols = max(1, available_width // 240)
        if hasattr(self, 'current_cols') and new_cols != self.current_cols:
             self.refresh_zones()
        super().resizeEvent(event)

    def _lighten_color(self, hex_color):
        # Helper simple para hover effect
        return hex_color # Simplification

    def toggle_delete_mode(self):
        self.delete_mode = not self.delete_mode
        if self.delete_mode:
            self.btn_delete.setText("LISTO")
            self.btn_delete.setStyleSheet("background-color: #d4af37; color: black;")
        else:
            self.btn_delete.setText("Eliminar")
            self.btn_delete.setStyleSheet("") # Revert to QSS class
            self.btn_delete.setObjectName("DangerButton") 
            # Force style reload trick
            self.btn_delete.style().unpolish(self.btn_delete)
            self.btn_delete.style().polish(self.btn_delete)
            
        self.refresh_zones()

    def add_zone_popup(self):
        # Native Qt Dialog
        dialog = QDialog(self)
        dialog.setWindowTitle("Nueva Mesa")
        dialog.setFixedSize(300, 150)
        
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("Nombre:"))
        
        entry = QLineEdit()
        layout.addWidget(entry)
        
        btn = QPushButton("Guardar")
        btn.setObjectName("SuccessButton")
        btn.clicked.connect(dialog.accept)
        layout.addWidget(btn)
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            name = entry.text().strip()
            if name:
                self.zone_model.create_zone(name, ZONE_TYPE_TABLE)
                self.refresh_zones()

    def delete_zone(self, zone_id):
        if self.order_model.get_active_order(zone_id):
            QMessageBox.critical(self, "Error", "Mesa ocupada")
            return
            
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Confirmar")
        msg_box.setText("¿Eliminar mesa?")
        msg_box.setIcon(QMessageBox.Icon.Question)
        
        btn_si = msg_box.addButton("Sí", QMessageBox.ButtonRole.YesRole)
        btn_no = msg_box.addButton("No", QMessageBox.ButtonRole.NoRole)
        
        msg_box.setStyleSheet("background-color: #1e293b; color: white; QPushButton { padding: 5px 15px; }")
        btn_si.setStyleSheet("background-color: #ef4444; color: white;")
        btn_no.setStyleSheet("background-color: #475569; color: white;")
        
        msg_box.exec()

        if msg_box.clickedButton() == btn_si:
            self.zone_model.delete_zone(zone_id)
            self.refresh_zones()

    def open_zone(self, zone):
        # Abrir Ventana de Pedidos Modal (Bloquea el resto hasta cerrar)
        from src.views.order_view_qt import OrderView # Import local to avoid circular issues
        dialog = OrderView(self.window(), zone['id'], zone['name'], self.current_user, self.refresh_zones)
        dialog.exec()
        
        self.refresh_zones()
