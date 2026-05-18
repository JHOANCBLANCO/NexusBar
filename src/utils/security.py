import hashlib
import uuid
import subprocess
import os
import sys
import platform
try:
    import winreg
except ImportError:
    pass # No es Windows

# SECRET SALT - Obtenido de Variables de Entorno para mayor seguridad
_FALLBACK_CONST = "NX_BR_26_SALT"
LICENSE_SECRET = os.environ.get("NEXUS_LICENSE_SECRET", hashlib.sha256(_FALLBACK_CONST.encode()).hexdigest()[:16])

def get_machine_id():
    """
    Obtiene un identificador único del hardware o sistema operativo.
    Persistido en un archivo local para garantizar que NUNCA cambie tras la primera generación,
    evitando problemas con VPNs, Wi-Fi aleatorio o interfaces de red inactivas.
    """
    # Intentar cargar un ID previamente persistido
    app_data = os.getenv('APPDATA')
    id_file = os.path.join(app_data, 'NexusBar', '.machine_id')
    
    if os.path.exists(id_file):
        try:
            with open(id_file, 'r', encoding='utf-8') as f:
                saved_id = f.read().strip()
                if saved_id and len(saved_id) >= 10:
                    return saved_id
        except Exception:
            pass

    # Si no existe, generamos uno altamente estable
    stable_id = None

    # 1. Intentar el número de serie del disco C: (Muy estable y no requiere privilegios de admin)
    if platform.system() == "Windows":
        try:
            import ctypes
            volumeNameBuffer = ctypes.create_unicode_buffer(1024)
            fileSystemNameBuffer = ctypes.create_unicode_buffer(1024)
            serial_number = ctypes.c_ulong(0)
            max_component_length = ctypes.c_ulong(0)
            file_system_flags = ctypes.c_ulong(0)
            
            rc = ctypes.windll.kernel32.GetVolumeInformationW(
                "C:\\",
                volumeNameBuffer,
                ctypes.sizeof(volumeNameBuffer),
                ctypes.byref(serial_number),
                ctypes.byref(max_component_length),
                ctypes.byref(file_system_flags),
                fileSystemNameBuffer,
                ctypes.sizeof(fileSystemNameBuffer)
            )
            if rc and serial_number.value:
                stable_id = f"DSK-{serial_number.value}"
        except Exception:
            pass

    # 2. Intentar WMI (Placa base) si lo anterior falla
    if not stable_id:
        try:
            cmd = 'wmic csproduct get uuid'
            output = subprocess.check_output(cmd, shell=True, stderr=subprocess.DEVNULL).decode()
            uuid_str = output.split('\n')[1].strip()
            if uuid_str and len(uuid_str) >= 10 and not all(c in 'Ff-0 ' for c in uuid_str):
                stable_id = uuid_str
        except Exception:
            pass

    # 3. Intentar MachineGuid del Registro de Windows (Acceso de solo lectura)
    if not stable_id and platform.system() == "Windows" and 'winreg' in sys.modules:
        try:
            # Abrir explícitamente con derechos de lectura mínimos (KEY_QUERY_VALUE) para evitar PermissionError
            registry = winreg.ConnectRegistry(None, winreg.HKEY_LOCAL_MACHINE)
            key = winreg.OpenKey(registry, r"SOFTWARE\Microsoft\Cryptography", 0, winreg.KEY_QUERY_VALUE)
            machine_guid, _ = winreg.QueryValueEx(key, "MachineGuid")
            winreg.CloseKey(key)
            if machine_guid:
                stable_id = machine_guid
        except Exception:
            pass

    # 4. Fallback final: generar un UUID aleatorio único
    if not stable_id:
        import uuid
        stable_id = str(uuid.uuid4())

    # Persistir el ID generado para futuras llamadas
    try:
        os.makedirs(os.path.dirname(id_file), exist_ok=True)
        with open(id_file, 'w', encoding='utf-8') as f:
            f.write(stable_id)
    except Exception:
        pass

    return stable_id

def generate_license_key(machine_id):
    """
    Genera una licencia para un ID de máquina específico.
    Algoritmo: SHA256(MachineID + Secret).upper()[:24]
    """
    raw = f"{machine_id}{LICENSE_SECRET}"
    hashed = hashlib.sha256(raw.encode()).hexdigest().upper()
    # Formato legible: XXXX-XXXX-XXXX-XXXX
    short_hash = hashed[:16]
    return '-'.join(short_hash[i:i+4] for i in range(0, len(short_hash), 4))

def verify_license(key):
    """
    Verifica si la llave ingresada corresponde a esta máquina de manera segura.
    """
    cleaned_key = key.strip().upper()
    machine_id = get_machine_id()
    expected_key = generate_license_key(machine_id)
    return cleaned_key == expected_key

def get_license_path():
    """Ruta donde se guarda el archivo de licencia"""
    # Guardamos en AppData para persistencia o localmente
    app_data = os.getenv('APPDATA')
    path = os.path.join(app_data, 'NexusBar', 'license.key')
    
    # Asegurar que el directorio existe
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path

def save_license(key):
    try:
        with open(get_license_path(), 'w') as f:
            f.write(key.strip())
        return True
    except:
        return False

def load_stored_license():
    try:
        if os.path.exists(get_license_path()):
            with open(get_license_path(), 'r') as f:
                return f.read().strip()
    except:
        pass
    return None
