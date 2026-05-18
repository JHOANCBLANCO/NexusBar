from src.database.db import Database
from datetime import datetime

class ExpenseModel:
    def __init__(self):
        self.db = Database()

    def add_expense(self, description, amount, category, expense_type="Fijo"):
        date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.db.execute_query("INSERT INTO expenses (description, amount, category, expense_type, date) VALUES (?, ?, ?, ?, ?)",
                            (description, amount, category, expense_type, date))
        return True

    def get_all_expenses(self, limit=50, offset=0):
        return self.db.fetch_all(f"SELECT * FROM expenses ORDER BY date DESC LIMIT {limit} OFFSET {offset}")

    def get_total_expenses_count(self):
        res = self.db.fetch_one("SELECT COUNT(*) as cnt FROM expenses")
        return res['cnt'] if res else 0

    def delete_expense(self, expense_id):
        self.db.execute_query("DELETE FROM expenses WHERE id=?", (expense_id,))
        return True

    def update_expense(self, expense_id, description, amount, category, expense_type="Fijo"):
        try:
            query = "UPDATE expenses SET description=?, amount=?, category=?, expense_type=? WHERE id=?"
            self.db.execute_query(query, (description, amount, category, expense_type, expense_id))
            return True
        except:
            return False

    def get_expenses_by_date(self, start_date, end_date=None):
        if end_date:
            query = "SELECT * FROM expenses WHERE date >= ? AND date <= ? ORDER BY date DESC"
            return self.db.fetch_all(query, (start_date, end_date))
        else:
            query = "SELECT * FROM expenses WHERE date LIKE ? ORDER BY date DESC"
            return self.db.fetch_all(query, (f"{start_date}%",))
            query = "SELECT * FROM expenses WHERE date LIKE ? ORDER BY date DESC"
            return self.db.fetch_all(query, (f"{start_date}%",))

    def get_available_months(self):
        """Retorna lista de meses con gastos registrados (YYYY-MM)"""
        query = "SELECT DISTINCT strftime('%Y-%m', date) as month FROM expenses ORDER BY month DESC"
        return [r['month'] for r in self.db.fetch_all(query)]

    def get_filtered_expenses(self, month=None, category=None):
        """
        Filtra gastos dinámicamente.
        month: string 'YYYY-MM' o None
        category: string o None
        """
        query = "SELECT * FROM expenses WHERE 1=1"
        params = []
        
        if month and month != "Todos":
            query += " AND strftime('%Y-%m', date) = ?"
            params.append(month)
            
        if category and category != "Todas":
            query += " AND category = ?"
            params.append(category)
            
        query += " ORDER BY date DESC"
        return self.db.fetch_all(query, tuple(params))
