import sys
from src.utils.security import generate_license_key

def main():
    print("=== GOLD BAR KEY GENERATOR ===")
    
    if len(sys.argv) > 1:
        machine_id = sys.argv[1]
    else:
        machine_id = input("Ingrese el ID de Máquina del Cliente: ").strip()
    
    if not machine_id:
        print("Error: ID requerido.")
        return

    key = generate_license_key(machine_id)
    print("\n" + "="*40)
    print(f" LLAVE GENERADA: {key}")
    print("="*40 + "\n")
    print("Entregue esta llave al cliente.")

if __name__ == "__main__":
    main()
