from src.database.db import Database
from src.constants import ORDER_STATUS_OPEN, ORDER_STATUS_CLOSED
from datetime import datetime, timedelta

class StatsModel:
    def __init__(self):
        self.db = Database()

    def get_todays_sales(self):
        today = datetime.now().strftime("%Y-%m-%d")
        query = f"SELECT total FROM orders WHERE status='{ORDER_STATUS_CLOSED}' AND closed_at LIKE ?"
        sales = self.db.fetch_all(query, (f"{today}%",))
        return sum(r['total'] for r in sales)

    def get_open_tables_count(self):
        query = f"SELECT COUNT(*) as cnt FROM orders WHERE status='{ORDER_STATUS_OPEN}'"
        res = self.db.fetch_one(query)
        return res['cnt'] if res else 0

    def get_low_stock_count(self):
        # Use per-product threshold (min_stock)
        res = self.db.fetch_one("SELECT COUNT(*) as cnt FROM products WHERE stock <= min_stock AND is_active=1")
        return res['cnt'] if res else 0

    def get_low_stock_products(self):
        # Use per-product threshold (min_stock)
        return self.db.fetch_all("SELECT name, stock, min_stock FROM products WHERE stock <= min_stock AND is_active=1 ORDER BY stock ASC")

    def get_sales_breakdown(self, mode):
        """
        Retorna detalle de ventas por producto para el periodo dado.
        mode: 'day', 'week', 'month'
        """
        now = datetime.now()
        start_date = ""
        query_filter = ""
        params = ()

        if mode == "day":
            start_date = now.strftime("%Y-%m-%d")
            query_filter = "AND o.closed_at LIKE ?"
            params = (f"{start_date}%",)
        elif mode == "week":
            monday = now - timedelta(days=now.weekday())
            start_date = monday.strftime("%Y-%m-%d")
            query_filter = "AND o.closed_at >= ?"
            params = (f"{start_date} 00:00:00",)
        else: # month
            start_date = now.strftime("%Y-%m")
            query_filter = "AND o.closed_at LIKE ?"
            params = (f"{start_date}%",)

        query = f"""
            SELECT p.name, SUM(oi.quantity) as qty, SUM(oi.subtotal) as subtotal
            FROM order_items oi
            JOIN orders o ON o.id = oi.order_id
            JOIN products p ON p.id = oi.product_id
            WHERE o.status='{ORDER_STATUS_CLOSED}' {query_filter}
            GROUP BY p.name
            ORDER BY subtotal DESC
        """
        return self.db.fetch_all(query, params)

    def get_sales_total(self, mode):
        """
        Retorna el total vendido (float) para el periodo.
        mode: 'day', 'week', 'month'
        """
        now = datetime.now()
        start_date = ""
        
        if mode == "day":
            start_date = now.strftime("%Y-%m-%d")
            query = f"SELECT SUM(total) as t FROM orders WHERE status='{ORDER_STATUS_CLOSED}' AND closed_at LIKE ?"
            res = self.db.fetch_one(query, (f"{start_date}%",))
        elif mode == "week":
            monday = now - timedelta(days=now.weekday())
            start_date = monday.strftime("%Y-%m-%d")
            query = f"SELECT SUM(total) as t FROM orders WHERE status='{ORDER_STATUS_CLOSED}' AND closed_at >= ?"
            res = self.db.fetch_one(query, (f"{start_date} 00:00:00",))
        else: # month
            start_date = now.strftime("%Y-%m")
            query = f"SELECT SUM(total) as t FROM orders WHERE status='{ORDER_STATUS_CLOSED}' AND closed_at LIKE ?"
            res = self.db.fetch_one(query, (f"{start_date}%",))

        return res['t'] if res and res['t'] else 0.0

    def get_inventory_summary(self):
        """
        Retorna {total_value: float, item_count: int}
        Calculado como SUM(stock * cost_price)
        """
        query = "SELECT SUM(stock * cost_price) as val, COUNT(*) as cnt FROM products WHERE is_active=1"
        res = self.db.fetch_one(query)
        return {
            'total_value': res['val'] if res and res['val'] else 0.0,
            'item_count': res['cnt'] if res else 0
        }

    def get_monthly_sales_history(self, limit=6):
        """
        Retorna lista de ultimos N meses con ventas.
        [{month: '2023-10', total: 150000}, ...]
        """
        query = f"""
            SELECT strftime('%Y-%m', closed_at) as month, SUM(total) as total
            FROM orders 
            WHERE status='{ORDER_STATUS_CLOSED}'
            GROUP BY month
            ORDER BY month DESC
            LIMIT ?
        """
        return self.db.fetch_all(query, (limit,))

    def get_sales_history(self, mode="month", limit=10):
        """
        Retorna historial agrupado por dia, semana o mes.
        Procesa las etiquetas en Python para ser más legibles.
        """
        fmt = '%Y-%m'
        if mode == 'day':
            fmt = '%Y-%m-%d'
        elif mode == 'week':
            fmt = '%Y-%W'
            
        groupBy = "strftime('"+fmt+"', closed_at)"
        
        query = f"""
            SELECT {groupBy} as label, SUM(total) as total
            FROM orders 
            WHERE status='{ORDER_STATUS_CLOSED}'
            GROUP BY label
            ORDER BY label DESC
            LIMIT ?
        """
        raw_results = self.db.fetch_all(query, (limit,))
        
        # Post-process for readability
        processed = []
        months_es = {
            "Jan": "Ene", "Feb": "Feb", "Mar": "Mar", "Apr": "Abr", "May": "May", "Jun": "Jun",
            "Jul": "Jul", "Aug": "Ago", "Sep": "Sep", "Oct": "Oct", "Nov": "Nov", "Dec": "Dic"
        }
        
        for r in raw_results:
            label = r['label']
            if mode == 'week' and '-' in label:
                try:
                    # Convert '2023-42' to 'Oct 16 - Oct 22'
                    year, week = map(int, label.split('-'))
                    # First day of week
                    start_date = datetime.strptime(f'{year}-W{week}-1', "%Y-W%W-%w")
                    end_date = start_date + timedelta(days=6)
                    
                    s_month = months_es.get(start_date.strftime('%b'), start_date.strftime('%b'))
                    e_month = months_es.get(end_date.strftime('%b'), end_date.strftime('%b'))
                    
                    label = f"{s_month} {start_date.day} - {e_month} {end_date.day}"
                except:
                    pass # Keep original if conversion fails
            
            # Translate regular Month mode too if needed (e.g. 2024-01 is fine, but if we used names...)
            # Current month mode returns YYYY-MM, so no translation needed there.
            
            processed.append({'label': label, 'total': r['total']})
            
        return processed
