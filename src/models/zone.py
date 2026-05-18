from src.database.db import Database

class ZoneModel:
    def __init__(self):
        self.db = Database()

    def get_all_zones(self):
        """Devuelve todas las mesas y barras activas."""
        return self.db.fetch_all("SELECT * FROM zones WHERE is_active=1")

    def create_zone(self, name, type_):
        try:
            self.db.execute_query("INSERT INTO zones (name, type) VALUES (?, ?)", (name, type_))
            return True
        except Exception:
            return False

    def delete_zone(self, zone_id):
        self.db.execute_query("UPDATE zones SET is_active=0 WHERE id=?", (zone_id,))
        return True
