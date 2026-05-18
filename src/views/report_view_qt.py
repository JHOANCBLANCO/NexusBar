from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, 
                             QDateEdit, QTabWidget, QMessageBox, QFileDialog)
from PyQt6.QtCore import Qt, QDate
from src.models.order import OrderModel
from src.models.expense import ExpenseModel
from src.utils import format_cop
import csv
from src.models.product import ProductModel

class ReportView(QWidget):
    def __init__(self, current_user):
        super().__init__()
        self.current_user = current_user
        self.order_model = OrderModel()
        self.expense_model = ExpenseModel()
        self.product_model = ProductModel()
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)

        # Header
        header_layout = QHBoxLayout()
        title = QLabel("Reportes y Auditoría")
        title.setObjectName("Header")
        header_layout.addWidget(title)
        layout.addLayout(header_layout)

        # Filter Bar
        filter_frame = QHBoxLayout()
        filter_frame.setSpacing(15)
        
        lbl_start = QLabel("Desde:")
        lbl_start.setStyleSheet("color: white; font-weight: bold;")
        self.date_start = QDateEdit()
        self.date_start.setCalendarPopup(True)
        self.date_start.setDate(QDate.currentDate().addDays(-7)) # Default 1 week
        self.date_start.setDisplayFormat("yyyy-MM-dd")
        self.date_start.setDisplayFormat("yyyy-MM-dd")
        self.date_start.setStyleSheet("""
            QDateEdit { padding: 5px; background: #1e293b; color: white; border: 1px solid #334155; }
            QCalendarWidget QWidget { background-color: #0f172a; color: white; }
            QCalendarWidget QToolButton { color: white; icon-size: 20px; }
            QCalendarWidget QMenu { background-color: #1e293b; color: white; }
            QCalendarWidget QSpinBox { background-color: #1e293b; color: white; }
        """)
        
        lbl_end = QLabel("Hasta:")
        lbl_end.setStyleSheet("color: white; font-weight: bold;")
        self.date_end = QDateEdit()
        self.date_end.setCalendarPopup(True)
        self.date_end.setDate(QDate.currentDate())
        self.date_end.setDisplayFormat("yyyy-MM-dd")
        self.date_end.setStyleSheet("""
            QDateEdit { padding: 5px; background: #1e293b; color: white; border: 1px solid #334155; }
            QCalendarWidget QWidget { background-color: #0f172a; color: white; }
            QCalendarWidget QToolButton { color: white; icon-size: 20px; }
            QCalendarWidget QMenu { background-color: #1e293b; color: white; }
            QCalendarWidget QSpinBox { background-color: #1e293b; color: white; }
        """)
        
        btn_gen = QPushButton("Generar Reporte")
        btn_gen.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_gen.setStyleSheet("background-color: #3498db; color: white; font-weight: bold; padding: 5px 15px; border-radius: 5px;")
        btn_gen.clicked.connect(self.generate_report)

        btn_export = QPushButton("💾 Exportar CSV")
        btn_export.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_export.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold; padding: 5px 15px; border-radius: 5px;")
        btn_export.clicked.connect(self.export_csv)

        filter_frame.addWidget(lbl_start)
        filter_frame.addWidget(self.date_start)
        filter_frame.addWidget(lbl_end)
        filter_frame.addWidget(self.date_end)
        filter_frame.addWidget(btn_gen)
        filter_frame.addStretch()
        filter_frame.addWidget(btn_export)
        
        layout.addLayout(filter_frame)

        # Tabs
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #334155; border-radius: 8px; background: #0f172a; }
            QTabBar::tab {
                background: #1e293b; color: #94a3b8; padding: 8px 15px; margin-right: 2px;
                border-top-left-radius: 5px; border-top-right-radius: 5px; font-weight: bold;
            }
            QTabBar::tab:selected { background: #d4af37; color: #0f172a; }
        """)
        
        # Tab Sales
        # Tab Sales
        self.table_sales = QTableWidget()
        self.table_sales.setColumnCount(7)
        self.table_sales.setHorizontalHeaderLabels(["ID", "Fecha", "Mesero", "Mesa", "Producto", "Cant.", "Subtotal"])
        self.table_sales.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table_sales.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch) # Product Name stretches
        self.table_sales.verticalHeader().setVisible(False)
        self.table_sales.setStyleSheet("QTableWidget { background: #0f172a; border: none; } QTableWidget::item { padding: 5px; }")
        
        # Tab Expenses
        self.table_expenses = QTableWidget()
        self.table_expenses.setColumnCount(5)
        self.table_expenses.setHorizontalHeaderLabels(["Fecha", "Tipo", "Categoría", "Descripción", "Monto"])
        self.table_expenses.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_expenses.verticalHeader().setVisible(False)
        self.table_expenses.setStyleSheet("QTableWidget { background: #0f172a; border: none; } QTableWidget::item { padding: 5px; }")
        
        self.tabs.addTab(self.table_sales, "Ventas Detalladas")
        self.tabs.addTab(self.table_expenses, "Gastos")
        
        layout.addWidget(self.tabs)
        
        # Financial Summary Dashboard
        summary_layout = QVBoxLayout()
        summary_layout.setSpacing(5)
        
        self.lbl_sales_summary = QLabel("Ventas Totales: $0")
        self.lbl_sales_summary.setStyleSheet("color: #34d399; font-size: 16px; font-weight: bold;")
        
        self.lbl_cost_summary = QLabel("Costos Variables (Inventario + Gastos Variables): $0")
        self.lbl_cost_summary.setStyleSheet("color: #f87171; font-size: 14px;")
        
        self.lbl_fixed_summary = QLabel("Gastos Fijos: $0")
        self.lbl_fixed_summary.setStyleSheet("color: #fb923c; font-size: 14px;")
        
        self.lbl_profit = QLabel("Utilidad Neta: $0")
        self.lbl_profit.setStyleSheet("color: white; font-size: 18px; font-weight: bold; margin-top: 10px;")
        
        self.lbl_breakeven = QLabel("Punto de Equilibrio (Ventas Mínimas): $0")
        self.lbl_breakeven.setStyleSheet("color: #60a5fa; font-size: 14px; font-weight: bold; margin-top: 5px;")
        
        summary_layout.addWidget(self.lbl_sales_summary)
        summary_layout.addWidget(self.lbl_cost_summary)
        summary_layout.addWidget(self.lbl_fixed_summary)
        summary_layout.addWidget(self.lbl_profit)
        summary_layout.addWidget(self.lbl_breakeven)
        
        layout.addLayout(summary_layout)

    def generate_report(self):
        s_date = self.date_start.date().toString("yyyy-MM-dd")
        # Fix: Capture full end day by appending time
        e_date = self.date_end.date().toString("yyyy-MM-dd") + " 23:59:59"
        
        # 1. Sales (Detailed)
        self.sales_data = self.order_model.get_sales_details(s_date, e_date)
        self.table_sales.setRowCount(len(self.sales_data))
        total_sales = 0
        total_cogs = 0 # Cost of Goods Sold (Costo de Inventario)
        
        for i, raw_row in enumerate(self.sales_data):
            row = dict(raw_row)
            self.table_sales.setItem(i, 0, QTableWidgetItem(str(row['order_id'])))
            self.table_sales.setItem(i, 1, QTableWidgetItem(row['closed_at']))
            self.table_sales.setItem(i, 2, QTableWidgetItem(row['user']))
            self.table_sales.setItem(i, 3, QTableWidgetItem(row['zone']))
            self.table_sales.setItem(i, 4, QTableWidgetItem(row['product']))
            self.table_sales.setItem(i, 5, QTableWidgetItem(str(row['quantity'])))
            
            val = int(row['subtotal'])
            total_sales += val
            self.table_sales.setItem(i, 6, QTableWidgetItem(format_cop(val)))
            
            # Add to COGS (unit_cost * quantity)
            unit_cost = int(row.get('unit_cost') or 0)
            total_cogs += unit_cost * int(row['quantity'])
            
            # Visual separation for different orders (Optional: Alternating colors based on ID?)
            # For now, simple zebra striping handles row readability, but logic handles content.
            
        # 2. Expenses
        self.expenses_data = self.expense_model.get_expenses_by_date(s_date, e_date)
        self.table_expenses.setRowCount(len(self.expenses_data))
        
        total_fixed_expenses = 0
        total_variable_expenses = 0
        
        for i, raw_row in enumerate(self.expenses_data):
            row = dict(raw_row)
            expense_type = row.get('expense_type', 'Fijo')
            self.table_expenses.setItem(i, 0, QTableWidgetItem(row['date']))
            self.table_expenses.setItem(i, 1, QTableWidgetItem(expense_type))
            self.table_expenses.setItem(i, 2, QTableWidgetItem(row['category']))
            self.table_expenses.setItem(i, 3, QTableWidgetItem(row['description']))
            
            val = int(row['amount'])
            if expense_type == 'Variable':
                total_variable_expenses += val
            else:
                total_fixed_expenses += val
                
            self.table_expenses.setItem(i, 4, QTableWidgetItem(format_cop(val)))
            
        # Summary & Financial Math
        total_variable_costs = total_variable_expenses + total_cogs
        net_profit = total_sales - total_variable_costs - total_fixed_expenses
        
        # Contribution Margin = (Sales - Variable Costs) / Sales
        contribution_margin = 0
        theoretical_margin = False
        
        if total_sales > 0:
            contribution_margin = (total_sales - total_variable_costs) / total_sales
        else:
            # Theoretical margin based on inventory if no sales
            aggs = self.product_model.get_inventory_value_aggregates()
            if aggs and aggs['total_sale']:
                total_sale_price = int(aggs['total_sale'])
                total_cost_price = int(aggs['total_cost'] or 0)
                if total_sale_price > 0:
                    contribution_margin = (total_sale_price - total_cost_price) / total_sale_price
                    theoretical_margin = True
            
        # Break-Even Point = Fixed Expenses / Contribution Margin
        break_even_point = 0
        if contribution_margin > 0:
            break_even_point = total_fixed_expenses / contribution_margin
            
        # Update UI
        self.lbl_sales_summary.setText(f"Ventas Totales: {format_cop(total_sales)}")
        self.lbl_cost_summary.setText(f"Costos Variables (Inventario. {format_cop(total_cogs)} + Gastos Var. {format_cop(total_variable_expenses)}): {format_cop(total_variable_costs)}")
        self.lbl_fixed_summary.setText(f"Gastos Fijos: {format_cop(total_fixed_expenses)}")
        
        profit_color = "#34d399" if net_profit >= 0 else "#ef4444"
        self.lbl_profit.setStyleSheet(f"color: {profit_color}; font-size: 18px; font-weight: bold; margin-top: 10px;")
        self.lbl_profit.setText(f"Utilidad Neta: {format_cop(net_profit)}")
        
        if total_fixed_expenses == 0:
            self.lbl_breakeven.setText("Punto de Equilibrio: $0 (No hay gastos fijos registrados hoy)")
        elif contribution_margin <= 0:
             self.lbl_breakeven.setText("Punto de Equilibrio: No calculable (El margen de contribución es negativo o cero)")
        else:
             suffix = " (Teórico basado en precios de inventario)" if theoretical_margin else ""
             self.lbl_breakeven.setText(f"Punto de Equilibrio (Ventas Mínimas necesarias para no perder dinero): {format_cop(break_even_point)}{suffix}")

    def export_csv(self):
        if not hasattr(self, 'sales_data'):
            QMessageBox.warning(self, "Alerta", "Primero genera un reporte.")
            return

        path, _ = QFileDialog.getSaveFileName(self, "Exportar Reporte", "reporte.csv", "CSV Files (*.csv)")
        if not path:
            return
            
        try:
            with open(path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                
                # Sales Block
                writer.writerow(["--- VENTAS DETALLADAS ---"])
                writer.writerow(["ID Orden", "Fecha", "Mesero", "Mesa", "Producto", "Cantidad", "Subtotal"])
                for r in self.sales_data:
                    writer.writerow([
                        r['order_id'], 
                        r['closed_at'], 
                        r['user'], 
                        r['zone'], 
                        r['product'],
                        r['quantity'],
                        r['subtotal']
                    ])
                
                writer.writerow([])
                
                # Expenses Block
                writer.writerow(["--- GASTOS ---"])
                writer.writerow(["Fecha", "Tipo", "Categoria", "Descripcion", "Monto"])
                for raw_r in self.expenses_data:
                    r = dict(raw_r)
                    writer.writerow([r['date'], r.get('expense_type', 'Fijo'), r['category'], r['description'], r['amount']])
                    
            QMessageBox.information(self, "Éxito", "Reporte exportado correctamente.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error exportando: {e}")
