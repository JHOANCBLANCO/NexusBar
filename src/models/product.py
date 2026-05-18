from src.database.db import Database
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class ProductModel:
    def __init__(self):
        self.db = Database()

    def get_all_products(self):
        return self.db.fetch_all("SELECT * FROM products WHERE is_active=1 ORDER BY name")

    def search_products(self, query="", low_stock_only=False, limit=50, offset=0):
        sql = "SELECT * FROM products WHERE is_active=1"
        params = []
        if query:
            sql += " AND name LIKE ?"
            params.append(f"{query.upper()}%")
        if low_stock_only:
            sql += " AND stock <= min_stock"
        
        sql += f" ORDER BY name LIMIT {limit} OFFSET {offset}"
        return self.db.fetch_all(sql, tuple(params))

    def get_total_products_count(self, query="", low_stock_only=False):
        sql = "SELECT COUNT(*) as cnt FROM products WHERE is_active=1"
        params = []
        if query:
            sql += " AND name LIKE ?"
            params.append(f"{query.upper()}%")
        if low_stock_only:
            sql += " AND stock <= min_stock"
            
        res = self.db.fetch_one(sql, tuple(params))
        return res['cnt'] if res else 0

    def get_inventory_value_aggregates(self):
        sql = "SELECT SUM(sale_price) as total_sale, SUM(cost_price) as total_cost FROM products WHERE is_active=1 AND sale_price > 0"
        return self.db.fetch_one(sql)

    def create_product(self, name, stock, cost, sale, category="General", min_stock=5):
        try:
            name = name.upper().strip()
            query = "INSERT INTO products (name, stock, cost_price, sale_price, category, min_stock) VALUES (?, ?, ?, ?, ?, ?)"
            self.db.execute_query(query, (name, stock, cost, sale, category, min_stock))
            
            # Log inicial
            prod = self.db.fetch_one("SELECT id FROM products WHERE name=?", (name,))
            self.log_movement(prod['id'], stock, "Initial Stock", cost)
            return True
        except Exception as e:
            logger.error(f"Error create_product: {e}")
            return False

    def update_product(self, product_id, name, sale_price, category="General", is_active=1, min_stock=5):
        try:
            name = name.upper().strip()
            query = "UPDATE products SET name=?, sale_price=?, category=?, is_active=?, min_stock=? WHERE id=?"
            self.db.execute_query(query, (name, sale_price, category, is_active, min_stock, product_id))
            return True
        except Exception as e:
            logger.error(f"Error update_product: {e}")
            return False

    def update_stock(self, product_id, quantity, unit_cost=0.0, reason="Adjustment", is_bonus=False, commit=True):
        """
        Quantity puede ser positivo (entrada) o negativo (salida).
        unit_cost: Costo unitario de esta entrada específica.
        is_bonus: Si es True, no afecta el costo promedio (regalía).
        """
        product = self.db.fetch_one("SELECT stock, cost_price FROM products WHERE id=?", (product_id,))
        if not product: return False
        
        current_stock = product['stock']
        new_stock = current_stock + quantity
        
        self.db.execute_query("UPDATE products SET stock=? WHERE id=?", (new_stock, product_id), commit=commit)
        self.log_movement(product_id, quantity, reason, unit_cost, commit=commit)
        return True

    def delete_product(self, product_id):
        # Soft Delete
        self.db.execute_query("UPDATE products SET is_active=0 WHERE id=?", (product_id,))
        return True

    def log_movement(self, product_id, change, reason, unit_cost=0.0, commit=True):
        date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.db.execute_query("INSERT INTO inventory_log (product_id, change, reason, date, unit_cost) VALUES (?, ?, ?, ?, ?)",
                            (product_id, change, reason, date, unit_cost), commit=commit)

    def get_product(self, product_id):
        return self.db.fetch_one("SELECT * FROM products WHERE id=?", (product_id,))
        
    def get_product_history(self, product_id):
        return self.db.fetch_all("SELECT * FROM inventory_log WHERE product_id=? ORDER BY date DESC", (product_id,))
