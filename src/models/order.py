from src.database.db import Database
from datetime import datetime
from src.models.product import ProductModel
from src.constants import ORDER_STATUS_OPEN, ORDER_STATUS_CLOSED
import logging

logger = logging.getLogger(__name__)

class OrderModel:
    def __init__(self):
        self.db = Database()
        self.product_model = ProductModel()

    def get_active_order(self, zone_id):
        """Busca si hay un pedido abierto para esta mesa."""
        query = f"SELECT * FROM orders WHERE zone_id=? AND status='{ORDER_STATUS_OPEN}'"
        return self.db.fetch_one(query, (zone_id,))

    def get_all_active_orders(self):
        """
        Optimización: Obtener todas las órdenes abiertas de un tiro.
        Calculamos el total dinámicamente sumando los items para garantizar precisión absoluta.
        """
        query = f"""
            SELECT o.*, COALESCE(SUM(oi.subtotal), 0) as calculated_total
            FROM orders o
            LEFT JOIN order_items oi ON o.id = oi.order_id
            WHERE o.status = '{ORDER_STATUS_OPEN}'
            GROUP BY o.id
        """
        orders = self.db.fetch_all(query)
        # Mapear por zone_id para acceso O(1)
        return {o['zone_id']: o for o in orders}

    def create_order(self, zone_id, user_id):
        date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        query = f"INSERT INTO orders (zone_id, user_id, created_at, status) VALUES (?, ?, ?, '{ORDER_STATUS_OPEN}')"
        self.db.execute_query(query, (zone_id, user_id, date))
        return self.db.cursor.lastrowid

    def add_item(self, order_id, product_id, quantity):
        product = self.product_model.get_product(product_id)
        if not product: return False, "Producto no encontrado"
        
        # 1. Verificar stock actual
        if product['stock'] < quantity:
            return False, f"Stock insuficiente (Disponible: {product['stock']})"

        # FORCE INTEGER conversion to prevent float precision errors
        price = int(product['sale_price'])
        subtotal = price * int(quantity)

        try:
            # 2. Descontar Stock (Reserva Inmediata)
            # Esto evita "Race Condition" de sobreventa
            if not self.product_model.update_stock(product_id, -quantity, 0, f"Order #{order_id} Reserve", is_bonus=False, commit=False):
                return False, "Error al reservar stock"

            # 3. Agregar item
            self.db.execute_query(
                "INSERT INTO order_items (order_id, product_id, quantity, unit_price, subtotal) VALUES (?, ?, ?, ?, ?)",
                (order_id, product_id, quantity, price, subtotal),
                commit=False
            )

            # 4. Actualizar total
            self.update_order_total(order_id, commit=False)
            
            self.db.commit()
            return True, "Agregado"
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error add_item: {e}")
            return False, "Error interno al agregar"

    def remove_item(self, item_id):
        item = self.db.fetch_one("SELECT * FROM order_items WHERE id=?", (item_id,))
        if not item: return False

        try:
            # 1. Devolver Stock
            if not self.product_model.update_stock(item['product_id'], item['quantity'], 0, f"Order #{item['order_id']} Cancelled", commit=False):
                return False
            
            # 2. Borrar item
            self.db.execute_query("DELETE FROM order_items WHERE id=?", (item_id,), commit=False)
            
            # 3. Actualizar total
            self.update_order_total(item['order_id'], commit=False)
            
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error remove_item: {e}")
            return False

    def update_order_total(self, order_id, commit=True):
        # Calculate sum of subtotals
        res = self.db.fetch_one("SELECT SUM(subtotal) as t FROM order_items WHERE order_id=?", (order_id,))
        amount = int(res['t']) if res and res['t'] is not None else 0
        
        # Update Order (enforce int)
        self.db.execute_query("UPDATE orders SET total=? WHERE id=?", (amount, order_id), commit=commit)

    def get_order_items(self, order_id):
        query = """
            SELECT oi.*, p.name as product_name 
            FROM order_items oi 
            JOIN products p ON oi.product_id = p.id 
            WHERE oi.order_id=?
        """
        return self.db.fetch_all(query, (order_id,))

    def close_order(self, order_id):
        """
        Cierra la orden. El stock YA fue descontado al agregar los items.
        Solo actualizamos estado.
        """
        date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.db.execute_query(f"UPDATE orders SET status='{ORDER_STATUS_CLOSED}', closed_at=? WHERE id=?", (date, order_id))
        return True

    def get_orders_by_date(self, start_date, end_date):
        """
        Retorna ordenes cerradas en el rango.
        start_date: YYYY-MM-DD
        end_date: YYYY-MM-DD
        """
        # Append times to cover full days
        start = f"{start_date} 00:00:00"
        end = f"{end_date} 23:59:59"
        
        query = f"""
            SELECT o.id, o.total, o.closed_at, u.username as user, z.name as zone
            FROM orders o
            LEFT JOIN users u ON o.user_id = u.id
            LEFT JOIN zones z ON o.zone_id = z.id
            WHERE o.status='{ORDER_STATUS_CLOSED}' AND o.closed_at >= ? AND o.closed_at <= ?
            ORDER BY o.closed_at DESC
        """
        return self.db.fetch_all(query, (start, end))

    def get_sales_details(self, start_date, end_date):
        """
        Retorna items individuales de ordenes cerradas en el rango.
        Para reporte detallado: ID Orden, Fecha, Mesero, Mesa, Producto, Cantidad, Subtotal
        """
        start = f"{start_date} 00:00:00"
        end = f"{end_date} 23:59:59"
        
        query = f"""
            SELECT o.id as order_id, o.closed_at, u.username as user, z.name as zone,
                   p.name as product, oi.quantity, oi.unit_price, oi.subtotal,
                   p.cost_price as unit_cost
            FROM order_items oi
            JOIN orders o ON o.id = oi.order_id
            JOIN products p ON p.id = oi.product_id
            LEFT JOIN users u ON o.user_id = u.id
            LEFT JOIN zones z ON o.zone_id = z.id
            WHERE o.status='{ORDER_STATUS_CLOSED}' AND o.closed_at >= ? AND o.closed_at <= ?
            ORDER BY o.closed_at DESC, o.id DESC
        """
        return self.db.fetch_all(query, (start, end))
