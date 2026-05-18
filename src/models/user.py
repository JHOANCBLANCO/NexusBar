import os
from src.database.db import Database
import hashlib
from src.constants import ROLE_USER
import logging

logger = logging.getLogger(__name__)

class UserModel:
    def __init__(self):
        self.db = Database()

    def _hash_password(self, password, salt):
        """Combina password y salt para generar un hash seguro (SHA256)."""
        return hashlib.sha256((salt + password).encode()).hexdigest()

    def validate_login(self, username, password):
        # Buscar usuario por nombre (insensible a mayúsculas)
        query = "SELECT * FROM users WHERE lower(username)=lower(?) AND is_active=1"
        user = self.db.fetch_one(query, (username,))
        
        if not user:
            return None

        # 1. Verificar si tiene salt (Usuario Moderno o Migrado)
        if user['salt']:
            hashed_input = self._hash_password(password, user['salt'])
            if hashed_input == user['password']:
                return user
        
        # 2. Verificar Legacy (Sin Salt - Solo SHA256 directo)
        else:
            legacy_hash = hashlib.sha256(password.encode()).hexdigest()
            if legacy_hash == user['password']:
                # --- AUTO UPGRADE DE SEGURIDAD ---
                # El usuario entró con clave vieja correcta. La actualizamos a segura YA.
                new_salt = os.urandom(16).hex()
                new_secure_hash = self._hash_password(password, new_salt)
                
                self.db.execute_query(
                    "UPDATE users SET password=?, salt=? WHERE id=?", 
                    (new_secure_hash, new_salt, user['id'])
                )
                logger.info(f"Seguridad: Usuario {username} migrado a Salted Hash automáticamente.")
                return user

        return None

    def create_user(self, username, password, role=ROLE_USER):
        salt = os.urandom(16).hex()
        hashed_pw = self._hash_password(password, salt)
        
        try:
            query = "INSERT INTO users (username, password, salt, role) VALUES (?, ?, ?, ?)"
            self.db.execute_query(query, (username, hashed_pw, salt, role))
            return True
        except Exception:
            return False
            
    def get_all_users(self):
        return self.db.fetch_all("SELECT id, username, role FROM users WHERE is_active=1")

    def update_password(self, user_id, new_password):
        salt = os.urandom(16).hex()
        hashed_pw = self._hash_password(new_password, salt)
        query = "UPDATE users SET password=?, salt=? WHERE id=?"
        self.db.execute_query(query, (hashed_pw, salt, user_id))
        return True

    def update_role(self, user_id, new_role):
        query = "UPDATE users SET role=? WHERE id=?"
        try:
            self.db.execute_query(query, (new_role, user_id))
            return True
        except:
            return False

    def delete_user(self, user_id):
        # Soft delete
        query = "UPDATE users SET is_active=0 WHERE id=?"
        self.db.execute_query(query, (user_id,))
        return True
