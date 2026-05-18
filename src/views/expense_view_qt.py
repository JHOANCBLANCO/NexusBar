from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, 
                             QDialog, QLineEdit, QComboBox,
                             QMessageBox, QAbstractItemView, QAbstractSpinBox)
from PyQt6.QtCore import Qt
from src.models.expense import ExpenseModel
from src.utils import format_cop, FormattedCurrencyInput

class ExpenseView(QWidget):
    def __init__(self, current_user):
        super().__init__()
        self.current_user = current_user
        self.expense_model = ExpenseModel()
        self.setup_ui()
        self.load_expenses()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)

        # Header
        header_layout = QHBoxLayout()
        title = QLabel("Gestión de Gastos")
        title.setObjectName("Header")
        header_layout.addWidget(title)
        
        header_layout.addStretch()
        
        # Filter Container
        filter_layout = QHBoxLayout()
        filter_layout.setSpacing(10)
        
        # Month Filter
        self.cmb_month = QComboBox()
        self.cmb_month.addItem("Todos")
        self.cmb_month.setStyleSheet("min-width: 120px; padding: 5px;")
        self.cmb_month.currentTextChanged.connect(self.load_expenses)
        filter_layout.addWidget(self.cmb_month)
        
        # Category Filter
        self.cmb_category = QComboBox()
        self.cmb_category.addItems(["Todas", "Insumos", "Servicios", "Nómina", "Mantenimiento", "Crédito", "Otros"])
        self.cmb_category.setStyleSheet("min-width: 120px; padding: 5px;")
        self.cmb_category.currentTextChanged.connect(self.load_expenses)
        filter_layout.addWidget(self.cmb_category)
        
        # Type Filter
        self.cmb_type = QComboBox()
        self.cmb_type.addItems(["Todos (Tipo)", "Fijo", "Variable"])
        self.cmb_type.setStyleSheet("min-width: 120px; padding: 5px;")
        self.cmb_type.currentTextChanged.connect(self.load_expenses)
        filter_layout.addWidget(self.cmb_type)
        
        header_layout.addLayout(filter_layout)

        # Add Button
        btn_add = QPushButton("+ Registrar Gasto")
        btn_add.setObjectName("SuccessButton")
        btn_add.clicked.connect(self.open_add_dialog)
        header_layout.addWidget(btn_add)
        
        layout.addLayout(header_layout)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["Fecha", "Tipo", "Categoría", "Descripción", "Monto", "Acciones"])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        
        # Column Resizing
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents) # Fecha
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents) # Tipo
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch) # Description Stretches
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(5, 100) # Increased to prevent clipping
        
        layout.addWidget(self.table)
        
        # Styles
        self.table.setStyleSheet("QTableWidget::item { padding: 5px; }")

    def load_expenses(self):
        # 1. Populate Months (if empty only)
        if self.cmb_month.count() <= 1:
            months = self.expense_model.get_available_months()
            # Block signal to avoid double reload
            self.cmb_month.blockSignals(True)
            for m in months:
                if self.cmb_month.findText(m) == -1:
                    self.cmb_month.addItem(m)
            self.cmb_month.blockSignals(False)

        # 2. Get Filter Values
        month = self.cmb_month.currentText()
        category = self.cmb_category.currentText()
        expense_type = self.cmb_type.currentText()
        
        # 3. Fetch Data
        expenses = self.expense_model.get_filtered_expenses(month, category)
        self.table.setRowCount(0)
        
        row_idx = 0
        for exc_row in expenses:
            exc = dict(exc_row)
            # Client-side filter for type since get_filtered_expenses doesn't support it yet
            if expense_type != "Todos (Tipo)" and exc.get('expense_type', 'Fijo') != expense_type:
                continue
                
            self.table.insertRow(row_idx)
            self.table.setItem(row_idx, 0, QTableWidgetItem(exc['date']))
            self.table.setItem(row_idx, 1, QTableWidgetItem(exc.get('expense_type', 'Fijo')))
            self.table.setItem(row_idx, 2, QTableWidgetItem(exc['category']))
            self.table.setItem(row_idx, 3, QTableWidgetItem(exc['description']))
            self.table.setItem(row_idx, 4, QTableWidgetItem(format_cop(exc['amount'])))
            
            # Delete Button
            # Delete Button (Only Admin)
            container = QWidget()
            h_box = QHBoxLayout(container)
            h_box.setContentsMargins(2, 2, 2, 2) # Minimal margins
            h_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
            
            from src.constants import ROLE_ADMIN, ROLE_ADMIN_ES
            if self.current_user['role'] in [ROLE_ADMIN, ROLE_ADMIN_ES]:
                btn_del = QPushButton("🗑️")
                btn_del.setToolTip("Eliminar Gasto")
                btn_del.setFixedSize(40, 35) 
                btn_del.setCursor(Qt.CursorShape.PointingHandCursor)
                btn_del.setStyleSheet("background-color: #ef4444; color: white; border-radius: 6px; font-size: 14px;")
                btn_del.clicked.connect(lambda checked, eid=exc['id']: self.delete_expense(eid))
                h_box.addWidget(btn_del)
            
            self.table.setCellWidget(row_idx, 5, container)
            self.table.setRowHeight(row_idx, 50) # Explicitly increase row height
            row_idx += 1

    def open_add_dialog(self):
        dialog = ExpenseDialog(self)
        if dialog.exec():
            data = dialog.get_data()
            if self.expense_model.add_expense(data['description'], data['amount'], data['category'], data['expense_type']):
                self.load_expenses()
                QMessageBox.information(self, "Éxito", "Gasto registrado correctamente")
            else:
                QMessageBox.critical(self, "Error", "No se pudo registrar el gasto")

    def delete_expense(self, expense_id):
        msg = QMessageBox(self)
        msg.setWindowTitle("Confirmar")
        msg.setText("¿Eliminar este registro de gasto?")
        msg.setIcon(QMessageBox.Icon.Question)
        btn_si = msg.addButton("Sí, Eliminar", QMessageBox.ButtonRole.YesRole)
        msg.addButton("Cancelar", QMessageBox.ButtonRole.NoRole)
        
        msg.setStyleSheet("background-color: #1e293b; color: white;")
        btn_si.setStyleSheet("background-color: #ef4444; color: white;")
        
        msg.exec()
        
        if msg.clickedButton() == btn_si:
            self.expense_model.delete_expense(expense_id)
            self.load_expenses()

class ExpenseDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Registrar Gasto")
        self.setFixedSize(400, 580)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(20)
        
        # Header
        title = QLabel("💸 Registrar Gasto")
        title.setStyleSheet("font-size: 22px; font-weight: bold; color: #d4af37; margin-bottom: 20px;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        # Form Container
        form_layout = QVBoxLayout()
        form_layout.setSpacing(15)
        
        # Description
        lbl_desc = QLabel("Descripción del Gasto")
        lbl_desc.setStyleSheet("font-weight: bold; color: #cbd5e1;")
        self.inp_desc = QLineEdit()
        self.inp_desc.setPlaceholderText("Ej: Pago de luz, Compra limones...")
        form_layout.addWidget(lbl_desc)
        form_layout.addWidget(self.inp_desc)
        
        # Amount
        lbl_amount = QLabel("Monto ($)")
        lbl_amount.setStyleSheet("font-weight: bold; color: #cbd5e1;")
        self.inp_amount = FormattedCurrencyInput()
        self.inp_amount.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.inp_amount.setStyleSheet("""
            QDoubleSpinBox { 
                padding: 10px; font-size: 16px; 
                background: #1e293b; border: 1px solid #475569; border-radius: 6px; 
            }
            QDoubleSpinBox:focus { border: 1px solid #d4af37; }
        """)
        form_layout.addWidget(lbl_amount)
        form_layout.addWidget(self.inp_amount)
        
        # Type
        lbl_type = QLabel("Tipo de Gasto")
        lbl_type.setStyleSheet("font-weight: bold; color: #cbd5e1;")
        self.inp_type = QComboBox()
        self.inp_type.addItems(["Fijo", "Variable"])
        self.inp_type.setStyleSheet("""
             QComboBox { padding: 10px; font-size: 14px; background: #1e293b; border: 1px solid #475569; border-radius: 6px; }
             QComboBox::drop-down { border: none; }
        """)
        form_layout.addWidget(lbl_type)
        form_layout.addWidget(self.inp_type)
        
        # Category
        lbl_cat = QLabel("Categoría")
        lbl_cat.setStyleSheet("font-weight: bold; color: #cbd5e1;")
        self.inp_cat = QComboBox()
        self.inp_cat.addItems(["Servicios", "Nómina", "Insumos", "Mantenimiento", "Arriendo", "Crédito", "Otros"])
        self.inp_cat.setStyleSheet("""
             QComboBox { padding: 10px; font-size: 14px; background: #1e293b; border: 1px solid #475569; border-radius: 6px; }
             QComboBox::drop-down { border: none; }
        """)
        form_layout.addWidget(lbl_cat)
        form_layout.addWidget(self.inp_cat)
        
        layout.addLayout(form_layout)
        layout.addStretch()
        
        btn_save = QPushButton("GUARDAR GASTO")
        btn_save.setObjectName("SuccessButton")
        btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_save.setFixedHeight(50)
        btn_save.setStyleSheet("font-size: 16px; font-weight: bold; border-radius: 8px;")
        btn_save.clicked.connect(self.accept)
        layout.addWidget(btn_save)
        
    def get_data(self):
        return {
            'description': self.inp_desc.text().strip().upper(),
            'amount': self.inp_amount.value(),
            'category': self.inp_cat.currentText(),
            'expense_type': self.inp_type.currentText()
        }
