
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, 
                             QLineEdit, QDialog, QSpinBox, 
                             QMessageBox, QAbstractItemView, QCheckBox, QAbstractSpinBox,
                             QScrollArea)
from PyQt6.QtCore import Qt
from src.models.product import ProductModel
from src.utils import format_cop, FormattedCurrencyInput

from src.constants import ROLE_ADMIN, ROLE_ADMIN_ES

class InventoryView(QWidget):
    def __init__(self, current_user):
        super().__init__()
        self.current_user = current_user
        self.product_model = ProductModel()
        self.setup_ui()
        self.load_products()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)

        # Header
        header_layout = QHBoxLayout()
        title = QLabel("Gestión de Inventario")
        title.setObjectName("Header")
        header_layout.addWidget(title)
        
        header_layout.addStretch()
        
        # Search
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Buscar producto...")
        self.search_input.setFixedWidth(300)
        self.search_input.textChanged.connect(self.filter_products)
        self.search_input.textChanged.connect(self.filter_products)
        header_layout.addWidget(self.search_input)

        # Low Stock Filter
        self.chk_low_stock = QCheckBox("⚠️ Ver Stock Bajo")
        self.chk_low_stock.setStyleSheet("color: #e74c3c; font-weight: bold; font-size: 14px;")
        self.chk_low_stock.toggled.connect(self.filter_products)
        header_layout.addWidget(self.chk_low_stock)
        
        # Add Button (Only Admin)
        if self.current_user['role'] in [ROLE_ADMIN, ROLE_ADMIN_ES]:
            btn_add = QPushButton("+ Nuevo Producto")
            btn_add.setObjectName("SuccessButton")
            btn_add.clicked.connect(self.open_add_dialog)
            header_layout.addWidget(btn_add)
        
        layout.addLayout(header_layout)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(5) # Removed ID
        self.table.setHorizontalHeaderLabels(["Nombre", "Stock", "Costo", "Precio Venta", "Acciones"])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        
        # Column Resizing
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch) # Name stretches
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents) # Actions fit content
        
        layout.addWidget(self.table)
        
        # Styles for table
        self.table.setStyleSheet("""
             QTableWidget::item { padding: 5px; }
        """)

    def load_products(self):
        # Now delegates directly to the SQL-backed filter
        self.filter_products()

    def refresh(self):
        """Alias for MainView to call on tab switch"""
        self.load_products()


    def filter_products(self):
        query = self.search_input.text().lower()
        show_low = self.chk_low_stock.isChecked()
        
        # Filtrado optimizado directo en servidor SQL
        filtered = self.product_model.search_products(query=query, low_stock_only=show_low, limit=2000)
        
        self.table.setRowCount(len(filtered))
        
        # Admin Check (Supports both English and Spanish role names)
        is_admin = self.current_user['role'] in [ROLE_ADMIN, ROLE_ADMIN_ES]
        
        for i, p in enumerate(filtered):
            # self.table.setItem(i, 0, QTableWidgetItem(str(p['id']))) # ID Removed
            
            # Check Low Stock
            min_stock = p['min_stock']
            is_low = p['stock'] <= min_stock
            
            # Name Item
            name_item = QTableWidgetItem(p['name'])
            if is_low:
                name_item.setIcon(self.style().standardIcon(self.style().StandardPixmap.SP_MessageBoxWarning))
                name_item.setToolTip(f"⚠️ Stock Bajo (Mínimo: {min_stock})")
                
            self.table.setItem(i, 0, name_item)
            
            # Stock Item
            stock_item = QTableWidgetItem(str(p['stock']))
            if is_low:
                stock_item.setForeground(Qt.GlobalColor.red)
            
            self.table.setItem(i, 1, stock_item)
            
            cost_text = format_cop(p['cost_price']) if is_admin else "***"
            self.table.setItem(i, 2, QTableWidgetItem(cost_text))
            self.table.setItem(i, 3, QTableWidgetItem(format_cop(p['sale_price'])))
            
            # Action Buttons Container
            container = QWidget()
            h_box = QHBoxLayout(container)
            h_box.setContentsMargins(2, 2, 2, 2)
            h_box.setSpacing(4)
            h_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
            
            # 1. ADD STOCK (Everyone)
            btn_stock = QPushButton("➕")
            btn_stock.setToolTip("Agregar Entrada de Stock")
            btn_stock.setFixedSize(35, 35)
            btn_stock.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_stock.setStyleSheet("background-color: #27ae60; color: white; border-radius: 6px; font-weight: bold; font-size: 14px;")
            btn_stock.clicked.connect(lambda checked, pid=p['id'], name=p['name']: self.open_stock_dialog(pid, name))
            h_box.addWidget(btn_stock)

            if is_admin:
                # 2. EDIT (Admin Only)
                btn_edit = QPushButton("✏️") 
                btn_edit.setToolTip("Editar Producto")
                btn_edit.setFixedSize(35, 35)
                btn_edit.setCursor(Qt.CursorShape.PointingHandCursor)
                btn_edit.setStyleSheet("background-color: #f1c40f; color: black; border-radius: 6px; font-weight: bold; font-size: 14px;")
                btn_edit.clicked.connect(lambda checked, pid=p['id']: self.open_edit_dialog(pid))
                h_box.addWidget(btn_edit)
                
                # 3. DELETE (Admin Only)
                btn_del = QPushButton("🗑️") 
                btn_del.setToolTip("Eliminar Producto")
                btn_del.setFixedSize(35, 35)
                btn_del.setCursor(Qt.CursorShape.PointingHandCursor)
                btn_del.setStyleSheet("background-color: #ef4444; color: white; border-radius: 6px; font-weight: bold; font-size: 14px;")
                btn_del.clicked.connect(lambda checked, pid=p['id']: self.delete_product(pid))
                h_box.addWidget(btn_del)
            
            self.table.setCellWidget(i, 4, container)
            self.table.setRowHeight(i, 50) # Taller rows

    def open_stock_dialog(self, product_id, product_name):
        dialog = StockEntryDialog(self, product_name)
        if dialog.exec():
            data = dialog.get_data()
            qty = data['quantity']
            cost = data['unit_cost']
            
            if qty > 0:
                self.product_model.update_stock(product_id, qty, cost, "Manual Entry")
                self.load_products()
                QMessageBox.information(self, "Éxito", f"Se agregaron {qty} unidades.")

    def open_add_dialog(self):
        dialog = ProductDialog(self)
        if dialog.exec():
            # Save
            data = dialog.get_data()
            try:
                self.product_model.create_product(
                    data['name'], 
                    data['stock'], 
                    data['cost'], 
                    data['price'], 
                    "General", # Category placeholder
                    data['min_stock']
                )
                self.load_products()
                QMessageBox.information(self, "Éxito", "Producto creado correctamente")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo crear: {e}")

    def open_edit_dialog(self, product_id):
        product = self.product_model.get_product(product_id)
        if not product: return
        
        dialog = ProductDialog(self, product)
        if dialog.exec():
            data = dialog.get_data()
            try:
                # Update basic info
                self.product_model.update_product(
                    product_id, 
                    data['name'], 
                    data['price'], 
                    "General",
                    data['active'],
                    data['min_stock']
                )
                
                # Update Stock if changed (Simple addition logic for now, or direct set?)
                # If editing via full dialog, maybe we just set absolute stock?
                # But to avoid confusion with "Add Stock", let's assume this dialog
                # is for correcting the ABSOLUTE count if needed, or we disable stock input here?
                # For safety, let's keep it as an override or diff.
                # If the user changed the stock number manually here, we assume an adjustment.
                if data['stock'] != product['stock']:
                     diff = data['stock'] - product['stock']
                     if diff != 0:
                         self.product_model.update_stock(product_id, diff, 0, "Admin Correction")

                self.load_products()
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Error al actualizar: {e}")

    def delete_product(self, product_id):
        msg = QMessageBox(self)
        msg.setWindowTitle("Confirmar")
        msg.setText("¿Eliminar este producto?")
        msg.setIcon(QMessageBox.Icon.Question)
        
        btn_si = msg.addButton("Sí", QMessageBox.ButtonRole.YesRole)
        msg.addButton("No", QMessageBox.ButtonRole.NoRole)
        
        msg.setStyleSheet("background-color: #1e293b; color: white; QPushButton { padding: 5px 15px; }")
        btn_si.setStyleSheet("background-color: #ef4444; color: white;")
        
        msg.exec()
        
        if msg.clickedButton() == btn_si:
            self.product_model.delete_product(product_id) # Should be soft delete
            self.load_products()

    def params_filter(self, filter_type):
        """External call to set filters"""
        if filter_type == "low_stock":
            self.chk_low_stock.setChecked(True)


class StockEntryDialog(QDialog):
    def __init__(self, parent=None, product_name=""):
        super().__init__(parent)
        self.setWindowTitle(f"Entrada: {product_name}")
        self.setFixedSize(450, 400)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(20)
        
        # Title
        title = QLabel("📦 Registrar Entrada")
        title.setStyleSheet("font-size: 22px; font-weight: bold; color: #d4af37; margin-bottom: 10px;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        # Inputs Container
        form_layout = QVBoxLayout()
        form_layout.setSpacing(15)
        
        # Quantity
        self.lbl_qty = QLabel("Cantidad Recibida")
        self.lbl_qty.setStyleSheet("font-weight: bold; color: #cbd5e1;")
        self.inp_qty = QSpinBox()
        self.inp_qty.setRange(1, 10000)
        self.inp_qty.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.inp_qty.setObjectName("FormInput")
        form_layout.addWidget(self.lbl_qty)
        form_layout.addWidget(self.inp_qty)

        # Cost
        self.lbl_cost = QLabel("Costo TOTAL Factura ($)")
        self.lbl_cost.setStyleSheet("font-weight: bold; color: #cbd5e1;")
        self.inp_total_cost = FormattedCurrencyInput()
        self.inp_total_cost.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.inp_total_cost.setObjectName("FormInput")
        form_layout.addWidget(self.lbl_cost)
        form_layout.addWidget(self.inp_total_cost)

        # Combo
        self.chk_promo = QCheckBox("Es Promoción / Regalo (Costo $0)")
        self.chk_promo.setStyleSheet("margin-top: 5px; color: #94a3b8;")
        self.chk_promo.toggled.connect(lambda c: self.inp_total_cost.setEnabled(not c))
        self.chk_promo.toggled.connect(lambda c: self.inp_total_cost.setValue(0) if c else None)
        form_layout.addWidget(self.chk_promo)
        
        layout.addLayout(form_layout)
        layout.addStretch()
        
        btn = QPushButton("CONFIRMAR ENTRADA")
        btn.setObjectName("SuccessButton")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFixedHeight(50)
        btn.setStyleSheet("font-size: 16px; font-weight: bold; border-radius: 8px;")
        btn.clicked.connect(self.accept)
        layout.addWidget(btn)

    def get_data(self):
        qty = self.inp_qty.value()
        total = self.inp_total_cost.value()
        unit_cost = int(total / qty) if qty > 0 else 0
        return {'quantity': qty, 'unit_cost': unit_cost}


class ProductDialog(QDialog):
    def __init__(self, parent=None, product=None):
        super().__init__(parent)
        self.setWindowTitle("Nuevo Producto" if not product else "Editar Producto")
        self.setFixedSize(500, 700)
        self.product = product
        self.setup_ui()
        self.populate_fields()
        
    def setup_ui(self):
        # Main Layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # Scroll Area for Content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: #0f172a; } QScrollBar { background: #0f172a; }")
        
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(15)
        
        # Header
        header_text = "✨ Nuevo Producto" if not self.product else "✏️ Editar Producto"
        title = QLabel(header_text)
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #d4af37; margin-bottom: 10px;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        # Form Elements
        self.create_label(layout, "Nombre del Producto")
        self.inp_name = QLineEdit()
        self.inp_name.setPlaceholderText("Ej: CERVEZA POKER")
        self.inp_name.setStyleSheet("padding: 10px; font-size: 14px; background: #1e293b; border: 1px solid #475569; border-radius: 6px; color: white;")
        layout.addWidget(self.inp_name)

        # Row 1: Stock + Min Stock
        row1 = QHBoxLayout()
        
        stock_container = QVBoxLayout()
        self.create_label(stock_container, "Stock Inicial")
        self.inp_stock = QSpinBox()
        self.inp_stock.setRange(0, 100000)
        self.inp_stock.setStyleSheet("padding: 8px; font-size: 14px; background: #1e293b; border: 1px solid #475569; border-radius: 6px;")
        stock_container.addWidget(self.inp_stock)
        row1.addLayout(stock_container)
        
        min_stock_container = QVBoxLayout()
        self.create_label(min_stock_container, "Alerta Mínimo")
        self.inp_min_stock = QSpinBox()
        self.inp_min_stock.setRange(0, 1000)
        self.inp_min_stock.setValue(5)
        self.inp_min_stock.setStyleSheet("padding: 8px; font-size: 14px; background: #1e293b; border: 1px solid #475569; border-radius: 6px;")
        min_stock_container.addWidget(self.inp_min_stock)
        row1.addLayout(min_stock_container)
        
        layout.addLayout(row1)

        # Cost Section
        self.create_label(layout, "Costo TOTAL Compra ($)")
        self.inp_cost_total = FormattedCurrencyInput()
        self.inp_cost_total.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.inp_cost_total.setObjectName("FormInput")
        layout.addWidget(self.inp_cost_total)
        
        self.chk_promo = QCheckBox("🎁 Es Promoción / Regalo (Costo $0)")
        self.chk_promo.setStyleSheet("margin-top: 5px; margin-bottom: 10px; color: #f1c40f; font-weight: bold; font-size: 14px;")
        self.chk_promo.toggled.connect(self.toggle_promo)
        layout.addWidget(self.chk_promo)
        
        layout.addSpacing(10)
        
        # Price Section
        self.create_label(layout, "Precio Venta Unitario")
        self.inp_price = FormattedCurrencyInput()
        self.inp_price.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.inp_price.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.inp_price.setObjectName("PriceInput")
        layout.addWidget(self.inp_price)
        
        layout.addStretch()
        
        # Save Button
        btn_save = QPushButton("GUARDAR PRODUCTO")
        btn_save.setObjectName("SuccessButton")
        btn_save.setFixedHeight(50)
        btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_save.setStyleSheet("font-size: 16px; font-weight: bold; border-radius: 8px; margin-top: 10px;")
        btn_save.clicked.connect(self.validate_and_accept)
        layout.addWidget(btn_save)
        
        scroll.setWidget(container)
        main_layout.addWidget(scroll)

    def create_label(self, layout, text):
        lbl = QLabel(text)
        lbl.setStyleSheet("font-weight: bold; color: #cbd5e1; margin-top: 5px;")
        layout.addWidget(lbl)

    def populate_fields(self):
        if self.product:
            self.inp_name.setText(self.product['name'])
            self.inp_stock.setValue(self.product['stock'])
            # Reverse calculate Total Cost: Unit Cost * Stock
            total_cost = self.product['cost_price'] * self.product['stock']
            self.inp_cost_total.setValue(total_cost)
            self.inp_price.setValue(self.product['sale_price'])
            
            if self.product['cost_price'] == 0:
                self.chk_promo.setChecked(True)
            
            # Min Stock
            if 'min_stock' in self.product:
                self.inp_min_stock.setValue(self.product['min_stock'])
    
    def validate_and_accept(self):
        # 1. Validate Name
        name = self.inp_name.text().strip()
        if not name:
            QMessageBox.warning(self, "Faltan datos", "El nombre del producto es obligatorio.")
            self.inp_name.setFocus()
            return

        # 2. Validate Price (Optional check, but usually price > 0 unless promo?)
        # User implies only cost promo, sale price might be 0? Let's allow 0 sale price if they want.
        
        stock = self.inp_stock.value()
        total_cost = self.inp_cost_total.value()
        sale_price = self.inp_price.value()
        is_promo = self.chk_promo.isChecked()
        
        # Calculate Unit Cost (Safe division, enforce int)
        unit_cost = 0
        if stock > 0:
            unit_cost = int(total_cost / stock)
            
        # PRICE VALIDATION (Alert if Sale < Cost)
        if not is_promo and sale_price < unit_cost:
            # Format numbers for better readability in the message
            msg = QMessageBox(self)
            msg.setWindowTitle("⚠️ Alerta de Precio")
            msg.setText(f"El precio de venta (${sale_price:,.0f}) es MENOR al costo unitario (${unit_cost:,.0f}).\n\n¿Esto es correcto?")
            msg.setIcon(QMessageBox.Icon.Warning)
            btn_yes = msg.addButton("Sí, es correcto", QMessageBox.ButtonRole.YesRole)
            msg.addButton("No, corregir", QMessageBox.ButtonRole.NoRole)
            msg.exec()
            
            if msg.clickedButton() != btn_yes:
                return # Block save
        
        self.accept()

    def toggle_promo(self, checked):
        self.inp_cost_total.setEnabled(not checked)
        if checked:
            self.inp_cost_total.setValue(0)
            
    def get_data(self):
        stock = self.inp_stock.value()
        total_cost = self.inp_cost_total.value()
        
        # Calculate Unit Cost (enforce int)
        unit_cost = 0
        if not self.chk_promo.isChecked() and stock > 0:
            unit_cost = int(total_cost / stock)
            
        return {
            'name': self.inp_name.text().strip().upper(),
            'stock': stock,
            'cost': unit_cost, # We return calculated UNIT COST as int
            'price': self.inp_price.value(),
            'active': 1,
            'min_stock': self.inp_min_stock.value()
        }
