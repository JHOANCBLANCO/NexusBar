from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, 
                             QGridLayout, QPushButton, QTabWidget, QTableWidget, QTableWidgetItem, QHeaderView, QDialog, QComboBox)
from PyQt6.QtCore import Qt
from src.models.stats import StatsModel
from src.utils import format_cop


class DashboardView(QWidget):
    def __init__(self, current_user, nav_callback=None):
        super().__init__()
        self.stats_model = StatsModel()
        self.cards = {}
        self.current_user = current_user
        self.nav_callback = nav_callback
        self.setup_ui()
        self.refresh()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)

        # Header
        header = QLabel("Dashboard")
        header.setObjectName("Header")
        layout.addWidget(header)

        # Tabs
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #334155; border-radius: 8px; background: #0f172a; }
            QTabBar::tab {
                background: #1e293b;
                color: #94a3b8;
                padding: 10px 20px;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                margin-right: 2px;
                font-weight: bold;
            }
            QTabBar::tab:selected {
                background: #d4af37;
                color: #0f172a;
            }
            QTabBar::tab:hover {
                background: #334155;
            }
        """)
        
        self.setup_summary_tab()
        self.setup_history_tab()
        self.setup_inventory_tab()
        
        layout.addWidget(self.tabs)

    def setup_summary_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(20, 20, 20, 20)
        
        grid = QGridLayout()
        grid.setSpacing(20)
        
        self.create_card(grid, "Ventas Hoy", 0, 0, "sales_day")
        self.create_card(grid, "Mesas Abiertas", 0, 1, "open_tables")
        
        # Clickable Low Stock Card
        self.create_card(grid, "Stock Bajo", 0, 2, "low_stock", 
                         click_action=lambda: self.nav_callback("Inventario", params={"filter": "low_stock"}) if self.nav_callback else None)
                         
        self.create_card(grid, "Ventas Semana", 1, 0, "sales_week")
        self.create_card(grid, "Ventas Mes", 1, 1, "sales_month")
        
        layout.addLayout(grid)
        layout.addStretch()
        self.tabs.addTab(tab, "Resumen Operativo")

    def setup_history_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Header Row with Title and Filter
        hist_header = QHBoxLayout()
        lbl = QLabel("Historial de Ventas")
        lbl.setStyleSheet("color: white; font-size: 18px; font-weight: bold;")
        hist_header.addWidget(lbl)
        
        hist_header.addStretch()
        
        self.cmb_history = QComboBox()
        self.cmb_history.addItems(["Mensual", "Semanal", "Diario"])
        self.cmb_history.setStyleSheet("""
            QComboBox { padding: 5px 10px; background: #1e293b; color: white; border: 1px solid #475569; border-radius: 4px; }
            QComboBox::drop-down { border: none; }
        """)
        self.cmb_history.currentTextChanged.connect(self.load_history_data)
        hist_header.addWidget(self.cmb_history)
        
        layout.addLayout(hist_header)
        
        self.history_table = QTableWidget()
        self.history_table.setColumnCount(2)
        self.history_table.setHorizontalHeaderLabels(["Mes", "Total Ventas"])
        self.history_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.history_table.verticalHeader().setVisible(False)
        self.history_table.setStyleSheet("QTableWidget { background-color: #1e293b; border: none; } QTableWidget::item { padding: 10px; }")
        layout.addWidget(self.history_table)
        
        self.tabs.addTab(tab, "Histórico")

    def setup_inventory_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Summary Cards
        top_layout = QHBoxLayout()
        self.inv_value_card = QLabel("Valor Inventario: $0")
        self.inv_value_card.setStyleSheet("font-size: 20px; font-weight: bold; color: #27ae60;")
        top_layout.addWidget(self.inv_value_card)
        
        self.inv_count_card = QLabel("Total Items: 0")
        self.inv_count_card.setStyleSheet("font-size: 18px; color: #94a3b8;")
        top_layout.addWidget(self.inv_count_card)
        top_layout.addStretch()
        layout.addLayout(top_layout)
        
        layout.addSpacing(20)
        
        lbl = QLabel("Top Productos Vendidos (Mes Actual)")
        lbl.setStyleSheet("color: white; font-size: 16px; font-weight: bold;")
        layout.addWidget(lbl)
        
        self.top_products_table = QTableWidget()
        self.top_products_table.setColumnCount(3)
        self.top_products_table.setHorizontalHeaderLabels(["Producto", "Vendidos", "Total $"])
        self.top_products_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.top_products_table.verticalHeader().setVisible(False)
        self.top_products_table.setStyleSheet("QTableWidget { background-color: #1e293b; border: none; }")
        layout.addWidget(self.top_products_table)
        
        self.tabs.addTab(tab, "Inventario")

    def create_card(self, grid, title, r, c, key, click_action=None):
        frame = QFrame()
        frame.setObjectName("Card")
        frame.setFixedHeight(140)
        
        # Make clickable
        if click_action:
            frame.setCursor(Qt.CursorShape.PointingHandCursor)
            frame.mousePressEvent = lambda e: click_action()
        
        vbox = QVBoxLayout(frame)
        vbox.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        lbl_title = QLabel(title)
        lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_title.setStyleSheet("color: #94a3b8; font-size: 14px; font-weight: bold;")
        vbox.addWidget(lbl_title)
        
        lbl_value = QLabel("...")
        lbl_value.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_value.setStyleSheet("color: #d4af37; font-size: 24px; font-weight: bold;")
        vbox.addWidget(lbl_value)
        
        grid.addWidget(frame, r, c)
        self.cards[key] = lbl_value

    def refresh(self):
        # 1. Summary Tab
        self.cards['sales_day'].setText(format_cop(self.stats_model.get_sales_total('day')))
        self.cards['sales_week'].setText(format_cop(self.stats_model.get_sales_total('week')))
        self.cards['sales_month'].setText(format_cop(self.stats_model.get_sales_total('month')))
        self.cards['open_tables'].setText(str(self.stats_model.get_open_tables_count()))
        self.cards['low_stock'].setText(f"{self.stats_model.get_low_stock_count()} Items")
        
        # 2. History Tab
        self.load_history_data()

    def load_history_data(self):
        mode_map = {"Mensual": "month", "Semanal": "week", "Diario": "day"}
        current_text = self.cmb_history.currentText()
        mode = mode_map.get(current_text, "month")
        
        # Headers
        header_map = {"month": "Mes", "week": "Semana", "day": "Día"}
        self.history_table.setHorizontalHeaderLabels([header_map[mode], "Total Ventas"])
        
        history = self.stats_model.get_sales_history(mode, limit=12)
        self.history_table.setRowCount(len(history))
        for i, h in enumerate(history):
            self.history_table.setItem(i, 0, QTableWidgetItem(h['label']))
            self.history_table.setItem(i, 1, QTableWidgetItem(format_cop(h['total'])))

        # 3. Inventory Tab
        inv_summary = self.stats_model.get_inventory_summary()
        self.inv_value_card.setText(f"Valor Inventario: {format_cop(inv_summary['total_value'])}")
        self.inv_count_card.setText(f"Total Items: {inv_summary['item_count']}")
        
        top_prods = self.stats_model.get_sales_breakdown('month')
        self.top_products_table.setRowCount(len(top_prods))
        for i, p in enumerate(top_prods):
            self.top_products_table.setItem(i, 0, QTableWidgetItem(p['name']))
            self.top_products_table.setItem(i, 1, QTableWidgetItem(str(p['qty'])))
            self.top_products_table.setItem(i, 2, QTableWidgetItem(format_cop(p['subtotal'])))
