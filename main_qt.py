import sys
import logging
from pathlib import Path
from PyQt6.QtWidgets import QApplication, QMessageBox
from src.views.login_view_qt import LoginView
from src.utils.security import load_stored_license, verify_license
from src.views.license_dialog import LicenseDialog

# Configuración de Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def load_stylesheet(app):
    """Carga el archivo QSS para estilizar la aplicación."""
    try:
        if getattr(sys, 'frozen', False):
            base_path = Path(sys._MEIPASS)
        else:
            base_path = Path(__file__).parent
            
        style_path = base_path / "src" / "styles" / "main.qss"
        
        if style_path.exists():
            with open(style_path, "r", encoding='utf-8') as f:
                app.setStyleSheet(f.read())
            logger.info(f"Stylesheet loaded from {style_path}")
        else:
            logger.warning(f"Stylesheet not found at {style_path}")
            
    except PermissionError:
        logger.error(f"Permission denied when reading stylesheet at {style_path}")
    except Exception as e:
        logger.error(f"Failed to load stylesheet: {e}")

def check_license():
    """Verifica si existe una licencia válida, si no, pide una."""
    key = load_stored_license()
    if key and verify_license(key):
        return True
    
    # Si no hay llave o es inválida, mostrar dialogo
    dialog = LicenseDialog()
    return dialog.exec() == 1  # 1 = Accepted

from PyQt6.QtGui import QIcon

def main():
    try:
        app = QApplication(sys.argv)
        app.setApplicationName("Nexus Bar")
        
        # Set Window Icon
        icon_path = Path(__file__).parent / "assets" / "icon.ico"
        if icon_path.exists():
            app.setWindowIcon(QIcon(str(icon_path)))
            
        load_stylesheet(app)
        
        # --- LICENSE CHECK ---
        if not check_license():
            logger.warning("License check failed or cancelled. Exiting.")
            sys.exit(0)
            
        try:
            # Inicializar Login View de manera segura
            login_window = LoginView()
            login_window.show()
            logger.info("Application starting - LoginView shown")
        except Exception as e:
            logger.critical(f"Failed to initialize LoginView: {e}")
            QMessageBox.critical(None, "Critical Error", f"Fatal error initiating application:\n{e}")
            sys.exit(1)
        
        sys.exit(app.exec())
        
    except Exception as e:
        # Fallback para errores de QApplication o muy tempranos
        print(f"CRITICAL SYSTEM FAILURE: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
