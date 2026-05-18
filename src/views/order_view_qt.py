from PyQt6.QtWidgets import (QDialog, QWidget, QHBoxLayout, QVBoxLayout, QLabel, 
                             QPushButton, QLineEdit, QTableWidget, QTableWidgetItem, 
                             QHeaderView, QAbstractItemView, QMessageBox, QSpinBox)
from PyQt6.QtCore import Qt
from src.models.product import ProductModel
from src.models.order import OrderModel
from src.utils import format_cop

class OrderView(QDialog):
    def __init__(self, parent, zone_id, zone_name, current_user, close_callback):
        super().__init__(parent)
        self.zone_id = zone_id
        self.zone_name = zone_name
        self.current_user = current_user
        self.close_callback = close_callback
        
        self.product_model = ProductModel()
        self.order_model = OrderModel()
        
        self.setWindowTitle(f"Mesa: {zone_name}")
        self.resize(1100, 700)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowMaximizeButtonHint)
        
        # Determine active order or create simple struct
        self.active_order = self.order_model.get_active_order(zone_id)
        if not self.active_order:
            self.order_model.create_order(zone_id, current_user['id'])
            self.active_order = self.order_model.get_active_order(zone_id)

        self.setup_ui()
        self.load_products()
        self.load_order_items()

    def setup_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0,0,0,0)
        main_layout.setSpacing(0)

        # === 1. IZQUIERDA: MENÚ (40%) ===
        left_panel = QWidget()
        left_panel.setStyleSheet("background-color: #0f172a;")
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(20, 20, 10, 20)
        
        # Buscador
        search_container = QWidget()
        search_layout = QHBoxLayout(search_container)
        search_layout.setContentsMargins(0,0,0,0)
        
        lbl_search = QLabel("🔍")
        lbl_search.setStyleSheet("font-size: 24px;")
        search_layout.addWidget(lbl_search)
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar...")
        self.search_input.setFixedHeight(50)
        self.search_input.setObjectName("SearchInput")
        self.search_input.textChanged.connect(self.filter_products)
        search_layout.addWidget(self.search_input)
        left_layout.addWidget(search_container)
        
        # Tabla Productos Simplificada (Solo Nombres)
        self.product_table = QTableWidget()
        self.product_table.setColumnCount(1)
        self.product_table.setHorizontalHeaderLabels(["Selecciona Producto"])
        self.product_table.verticalHeader().setVisible(False)
        self.product_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.product_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.product_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.product_table.setStyleSheet("""
            QTableWidget {
                background-color: #1e293b;
                border: none;
                border-radius: 8px;
                font-size: 18px;
                outline: none;
            }
            QTableWidget::item { padding: 15px; border: none; }
            QTableWidget::item:selected { 
                background-color: #d4af37; 
                color: #0f172a; 
                outline: none;
                border: none;
            }
            QTableWidget::item:focus { outline: none; border: none; }
        """)
        left_layout.addWidget(self.product_table)
        main_layout.addWidget(left_panel, 40)

        # === 2. CENTRO: CONTROLES (20%) ===
        center_panel = QWidget()
        center_panel.setStyleSheet("background-color: #1e293b; border-right: 2px solid #334155;")
        center_layout = QVBoxLayout(center_panel)
        center_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        center_layout.setSpacing(30)
        
        lbl_qty = QLabel("CANTIDAD")
        lbl_qty.setStyleSheet("font-size: 16px; font-weight: bold; color: #94a3b8;")
        center_layout.addWidget(lbl_qty, 0, Qt.AlignmentFlag.AlignCenter)
        
        self.spin_qty = QSpinBox()
        self.spin_qty.setRange(1, 99)
        self.spin_qty.setValue(1)
        self.spin_qty.setFixedSize(120, 80)
        self.spin_qty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.spin_qty.setStyleSheet("""
            QSpinBox {
                font-size: 36px;
                font-weight: bold;
                background-color: #0f172a;
                color: #d4af37;
                border: 2px solid #d4af37;
                border-radius: 12px;
            }
            QSpinBox::up-button, QSpinBox::down-button { width: 40px; }
        """)
        center_layout.addWidget(self.spin_qty, 0, Qt.AlignmentFlag.AlignCenter)
        
        btn_add = QPushButton("AGREGAR\n➔")
        btn_add.setFixedSize(140, 100)
        btn_add.setObjectName("SuccessButton")
        btn_add.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                font-size: 20px;
                font-weight: bold;
                border-radius: 20px;
            }
            QPushButton:hover { background-color: #2ecc71; }
        """)
        btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_add.clicked.connect(self.add_item)
        center_layout.addWidget(btn_add, 0, Qt.AlignmentFlag.AlignCenter)
        
        main_layout.addWidget(center_panel, 20)

        # === 3. DERECHA: CUENTA (40%) ===
        right_panel = QWidget()
        right_panel.setStyleSheet("background-color: #0f172a;")
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(10, 20, 20, 20)
        
        # Título Mesa
        lbl_table = QLabel(f"Mesa: {self.zone_name}")
        lbl_table.setStyleSheet("font-size: 24px; font-weight: bold; color: #f1f5f9;")
        lbl_table.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right_layout.addWidget(lbl_table)
        
        right_layout.addSpacing(10)
        
        # Lista
        self.order_list = QTableWidget()
        self.order_list.setColumnCount(4) # Increased to 4
        self.order_list.setHorizontalHeaderLabels(["#", "Detalle", "$ Total", ""])
        self.order_list.verticalHeader().setVisible(False)
        self.order_list.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.order_list.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.order_list.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        
        self.order_list.setStyleSheet("""
            QTableWidget {
                background-color: #1e293b;
                border: none;
                border-radius: 8px;
                font-size: 16px;
            }
            QHeaderView::section { background-color: #334155; padding: 5px; }
        """)
        right_layout.addWidget(self.order_list)
        
        # Total
        self.lbl_total = QLabel("$ 0")
        self.lbl_total.setFixedHeight(60)

        self.lbl_total.setStyleSheet("""
            background-color: #1e293b; 
            color: #27ae60; 
            font-size: 36px; 
            font-weight: bold; 
            border-radius: 10px;
            padding: 0 10px;
        """)
        self.lbl_total.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        right_layout.addWidget(self.lbl_total)
        
        right_layout.addSpacing(10)
        
        btn_close = QPushButton("COBRAR")
        btn_close.setFixedHeight(70)
        btn_close.setObjectName("PrimaryButton")
        btn_close.setStyleSheet("""
            QPushButton {
                background-color: #d4af37;
                color: #0f172a;
                font-size: 24px;
                font-weight: bold;
                border-radius: 12px;
            }
            QPushButton:hover { background-color: #f1c40f; }
        """)
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.clicked.connect(self.close_order)
        right_layout.addWidget(btn_close)
        
        btn_back = QPushButton("Volver")
        btn_back.setStyleSheet("background: transparent; color: #94a3b8; text-decoration: underline;")
        btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_back.clicked.connect(self.close)
        right_layout.addWidget(btn_back)

        main_layout.addWidget(right_panel, 40)

    def load_products(self):
        self.all_products = self.product_model.get_all_products()
        self.filter_products()

    def filter_products(self):
        query = self.search_input.text().lower()
        filtered = [p for p in self.all_products 
                   if (p['is_active'] and (query in p['name'].lower()))]
        
        self.product_table.setRowCount(len(filtered))
        self.displayed_products = filtered # Cache for click index
        
        for i, p in enumerate(filtered):
            # Name + Stock
            display_text = f"{p['name']} ({p['stock']})"
            item = QTableWidgetItem(display_text)
            item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            
            # Stock color warning
            if p['stock'] <= 5:
                item.setForeground(Qt.GlobalColor.red)
                
            self.product_table.setItem(i, 0, item)

    def add_item(self):
        # Get selected row
        rows = self.product_table.selectionModel().selectedRows()
        if not rows:
            QMessageBox.information(self, "Info", "Seleccione un producto de la lista")
            return
            
        row_idx = rows[0].row()
        product = self.displayed_products[row_idx]
        qty = self.spin_qty.value()
        
        # Add to DB (Model handles stock check)
        success, msg = self.order_model.add_item(self.active_order['id'], product['id'], qty)
        
        if not success:
            QMessageBox.warning(self, "Error", msg)
            return
        
        # Refresh
        self.spin_qty.setValue(1) # Reset quantity
        self.load_order_items()
        self.load_products() # To update stock view if we displayed it
        
    def remove_item(self, item_id):
        # Custom Dialog for Spanish Buttons
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Confirmar")
        msg_box.setText("¿Eliminar este producto?")
        msg_box.setIcon(QMessageBox.Icon.Question)
        
        btn_si = msg_box.addButton("Sí", QMessageBox.ButtonRole.YesRole)
        btn_no = msg_box.addButton("No", QMessageBox.ButtonRole.NoRole)
        
        msg_box.setStyleSheet("block_of_styles_defined_in_close_order_is_reused_implicitly_by_inheritance_or_we_set_global")
        # Reuse simple style or rely on global, but here we set explicitly for consistency
        msg_box.setStyleSheet("background-color: #1e293b; color: white; QPushButton { padding: 5px 15px; }")
        btn_si.setStyleSheet("background-color: #ef4444; color: white;") # Red for delete
        btn_no.setStyleSheet("background-color: #475569; color: white;")
        
        msg_box.exec()
        
        if msg_box.clickedButton() == btn_si:
            if self.order_model.remove_item(item_id):
                self.load_order_items()
                self.load_products() # Refresh stock
            else:
                QMessageBox.critical(self, "Error", "No se pudo eliminar el item")

    def load_order_items(self):
        items = self.order_model.get_order_items(self.active_order['id'])
        self.order_list.setRowCount(len(items))
        
        total = 0
        for i, item in enumerate(items):
            self.order_list.setItem(i, 0, QTableWidgetItem(str(item['quantity'])))
            self.order_list.setItem(i, 1, QTableWidgetItem(item['product_name']))
            
            # item['unit_price'] instead of 'price'
            subtotal = item['quantity'] * item['unit_price']
            total += subtotal
            self.order_list.setItem(i, 2, QTableWidgetItem(format_cop(subtotal)))
            
            # Delete Button
            btn_del = QPushButton("🗑️")
            btn_del.setFixedSize(40, 30)
            btn_del.setStyleSheet("background-color: #ef4444; color: white; border-radius: 5px; font-weight: bold;")
            btn_del.setCursor(Qt.CursorShape.PointingHandCursor)
            # Use partial or lambda with captured variable
            btn_del.clicked.connect(lambda checked, item_id=item['id']: self.remove_item(item_id))
            
            # Helper logic to center widget
            cell_widget = QWidget()
            layout_cell = QHBoxLayout(cell_widget)
            layout_cell.setContentsMargins(0,0,0,0)
            layout_cell.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout_cell.addWidget(btn_del)
            self.order_list.setCellWidget(i, 3, cell_widget)

            
        self.lbl_total.setText(f"Total: {format_cop(total)}")

    def close_order(self):
        # Custom Dialog to completely avoid native styling
        dialog = QDialog(self)
        dialog.setWindowTitle("Cobrar")
        dialog.setFixedSize(450, 200)
        dialog.setStyleSheet("background-color: #0f172a; color: white;")
        
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(30,30,30,30)
        
        lbl = QLabel(f"¿Cerrar mesa y cobrar {self.lbl_total.text()}?")
        lbl.setStyleSheet("font-size: 18px; color: white; font-weight: bold;")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(lbl)
        
        layout.addSpacing(20)
        
        btn_layout = QHBoxLayout()
        btn_si = QPushButton("Sí, Cobrar")
        btn_si.setFixedHeight(45)
        btn_si.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_si.setStyleSheet("background-color: #27ae60; color: white; border-radius: 8px; font-weight: bold; font-size: 16px;")
        btn_si.clicked.connect(dialog.accept)
        
        btn_no = QPushButton("Cancelar")
        btn_no.setFixedHeight(45)
        btn_no.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_no.setStyleSheet("background-color: #475569; color: white; border-radius: 8px; font-weight: bold; font-size: 16px;")
        btn_no.clicked.connect(dialog.reject)
        
        btn_layout.addWidget(btn_si)
        btn_layout.addWidget(btn_no)
        layout.addLayout(btn_layout)
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.order_model.close_order(self.active_order['id'])
            self.close_callback() # Notify refresh
            self.accept()
