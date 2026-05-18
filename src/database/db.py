import sqlite3
import hashlib
from datetime import datetime
import os
from src.constants import (
    ROLE_ADMIN, ROLE_USER, 
    ORDER_STATUS_OPEN, ORDER_STATUS_CLOSED, ORDER_STATUS_CANCELLED,
    ZONE_TYPE_TABLE, ZONE_TYPE_BAR
)
import logging

import sys

logger = logging.getLogger(__name__)

# Configurar ruta robusta para la base de datos (Soporte PyInstaller & Permisos de Windows)
def get_db_path():
    db_name = "bar_system.db"
    
    if getattr(sys, 'frozen', False):
        # Estamos corriendo desde el .exe compilado
        # Guardar BD en AppData para evitar errores de permisos en "Archivos de Programa"
        # y garantizar que los datos no se borren en cada actualización.
        app_data_dir = os.path.join(os.getenv('APPDATA'), "NexusBar")
        os.makedirs(app_data_dir, exist_ok=True)
        return os.path.join(app_data_dir, db_name)
    else:
        # Modo Desarrollo (local)
        return os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), db_name)

DB_NAME = get_db_path()

class Database:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Database, cls).__new__(cls)
            cls._instance.init_db()
        return cls._instance

    def init_db(self):
        """Inicializa la conexión y estructura si no existe."""
        self.conn = sqlite3.connect(DB_NAME)
        self.conn.row_factory = sqlite3.Row  # Para acceder a columnas por nombre
        self.cursor = self.conn.cursor()
        self.create_tables()
        self.seed_data()

    def get_connection(self):
        return self.conn

    def create_tables(self):
        # Tabla de Versión
        self.cursor.execute("CREATE TABLE IF NOT EXISTS schema_version (version INTEGER)")
        
        current_ver = self._get_db_version()
        target_ver = 4 # Target version
        
        if current_ver < 1:
            self.migrate_v1_base()
            self._set_db_version(1)
            
        if current_ver < 2:
            self.migrate_v2_salt()
            self._set_db_version(2)
            
        if current_ver < 3:
            self.migrate_v3_active_products()
            self._set_db_version(3)
            
        if current_ver < 4:
            self.migrate_v4_inventory_cost()
            self._set_db_version(4)

        if current_ver < 5:
            self.migrate_v5_settings()
            self._set_db_version(5)

        if current_ver < 6:
            self.migrate_v6_low_stock()
            self._set_db_version(6)
            
        if current_ver < 7:
            self.migrate_v7_expense_type()
            self._set_db_version(7)

        self.conn.commit()

    def _get_db_version(self):
        try:
            self.cursor.execute("SELECT version FROM schema_version LIMIT 1")
            res = self.cursor.fetchone()
            return res['version'] if res else 0
        except:
            return 0

    def _set_db_version(self, v):
        self.cursor.execute("DELETE FROM schema_version")
        self.cursor.execute("INSERT INTO schema_version (version) VALUES (?)", (v,))

    # --- MIGRATIONS ---
    def migrate_v1_base(self):
        logger.info("Migrating DB to v1 (Base)...")
        # 1. Usuarios (Base)
        self.cursor.execute(f'''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT '{ROLE_USER}',
            is_active INTEGER DEFAULT 1
        )''')
        # 2. Productos
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            stock INTEGER DEFAULT 0,
            cost_price REAL DEFAULT 0.0,
            sale_price REAL DEFAULT 0.0,
            category TEXT
        )''')
        # 3. Zonas
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS zones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            type TEXT NOT NULL,
            is_active INTEGER DEFAULT 1
        )''')
        # 4. Orders
        self.cursor.execute(f'''CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            zone_id INTEGER,
            user_id INTEGER,
            status TEXT DEFAULT '{ORDER_STATUS_OPEN}',
            total REAL DEFAULT 0.0,
            created_at TEXT,
            closed_at TEXT,
            FOREIGN KEY(zone_id) REFERENCES zones(id),
            FOREIGN KEY(user_id) REFERENCES users(id)
        )''')
        # 5. Order Items
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER,
            product_id INTEGER,
            quantity INTEGER,
            unit_price REAL,
            subtotal REAL,
            FOREIGN KEY(order_id) REFERENCES orders(id),
            FOREIGN KEY(product_id) REFERENCES products(id)
        )''')
        # 6. Expenses
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            amount REAL NOT NULL,
            category TEXT,
            expense_type TEXT DEFAULT 'Fijo',
            date TEXT NOT NULL
        )''')
        # 7. Inventory Log
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS inventory_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER,
            change INTEGER,
            reason TEXT,
            date TEXT,
            FOREIGN KEY(product_id) REFERENCES products(id)
        )''')

    def migrate_v2_salt(self):
        logger.info("Migrating DB to v2 (Salt)...")
        try:
            self.cursor.execute("ALTER TABLE users ADD COLUMN salt TEXT")
        except sqlite3.OperationalError: pass # Already exists

    def migrate_v3_active_products(self):
        logger.info("Migrating DB to v3 (Active Products)...")
        try:
            self.cursor.execute("ALTER TABLE products ADD COLUMN is_active INTEGER DEFAULT 1")
        except sqlite3.OperationalError: pass

    def migrate_v4_inventory_cost(self):
        logger.info("Migrating DB to v4 (Inventory Cost)...")
        try:
            self.cursor.execute("ALTER TABLE inventory_log ADD COLUMN unit_cost REAL")
        except sqlite3.OperationalError: pass

    def migrate_v5_settings(self):
        logger.info("Migrating DB to v5 (Settings)...")
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )''')
        # Default Low Stock Threshold
        self.cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('low_stock_threshold', '5')")

    def migrate_v6_low_stock(self):
        logger.info("Migrating DB to v6 (Low Stock per Product)...")
        try:
            self.cursor.execute("ALTER TABLE products ADD COLUMN min_stock INTEGER DEFAULT 5")
        except sqlite3.OperationalError: pass

    def migrate_v7_expense_type(self):
        logger.info("Migrating DB to v7 (Expense Type)...")
        try:
            self.cursor.execute("ALTER TABLE expenses ADD COLUMN expense_type TEXT DEFAULT 'Fijo'")
        except sqlite3.OperationalError: pass

    def seed_data(self):
        """Datos iniciales requeridos."""
        
        # 1. Usuario SOPORTE (Siempre disponible) - 1016095229
        try:
            salt_sop = os.urandom(16).hex()
            sop_pw = hashlib.sha256((salt_sop + "1016095229").encode()).hexdigest()
            # Upsert or Ignore
            self.cursor.execute("INSERT OR IGNORE INTO users (username, password, salt, role, is_active) VALUES (?, ?, ?, ?, 1)",
                              ("Soporte", sop_pw, salt_sop, ROLE_ADMIN))
        except Exception as e:
            logger.error(f"Error seeding Soporte: {e}")

        # El usuario de Respaldo "Soporte" ya existe, 
        # No se deben crear usuarios administradores genéricos (admin/admin) 
        # por motivos de seguridad evidentes (Revisión de Código).

        # Mesas y Barras Iniciales
        self.cursor.execute("SELECT count(*) FROM zones")
        if self.cursor.fetchone()[0] == 0:
            initial_zones = []
            for i in range(1, 6):
                initial_zones.append((f"Mesa {i}", ZONE_TYPE_TABLE))
            initial_zones.append(("Barra 1", ZONE_TYPE_BAR))
            initial_zones.append(("Barra 2", ZONE_TYPE_BAR))
            
            self.cursor.executemany("INSERT INTO zones (name, type) VALUES (?, ?)", initial_zones)
        
        self.conn.commit()

    def execute_query(self, query, params=(), commit=True):
        cursor = self.conn.cursor()
        try:
            cursor.execute(query, params)
            if commit:
                self.conn.commit()
            return cursor
        except Exception as e:
            logger.error(f"DB Error: {e}")
            if commit:
                self.conn.rollback()
            raise e

    def fetch_all(self, query, params=()):
        cursor = self.conn.cursor()
        try:
            cursor.execute(query, params)
            return cursor.fetchall()
        finally:
            cursor.close()

    def fetch_one(self, query, params=()):
        cursor = self.conn.cursor()
        try:
            cursor.execute(query, params)
            return cursor.fetchone()
        finally:
            cursor.close()
    
    def get_setting(self, key, default=None):
        res = self.fetch_one("SELECT value FROM settings WHERE key=?", (key,))
        return res['value'] if res else default

    def set_setting(self, key, value):
        self.execute_query("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, str(value)))
    
    def commit(self):
        self.conn.commit()

    def rollback(self):
        self.conn.rollback()

    def close(self):
        self.conn.close()
