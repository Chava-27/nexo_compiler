"""
NEXO Runtime Launcher - Versión Final
"""
import sys
import json
import os

# Ajuste de ruta para PyInstaller
if getattr(sys, 'frozen', False):
    # En modo .exe, los archivos están en el directorio temporal _MEIPASS
    BASE_DIR = sys._MEIPASS
else:
    # En modo script, buscamos la carpeta vm en el directorio padre
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.dirname(BASE_DIR))

from vm.nexo_vm import NexoVM

def load_obj(obj_path: str) -> list:
    with open(obj_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    # Intento de parseo de JSON
    try:
        data = json.loads(content)
        return data["__bytecode__"]
    except:
        # Fallback a formato dual si es necesario
        s = content.find("; --- BEGIN NEXO JSON ---")
        e = content.find("; --- END NEXO JSON ---")
        return json.loads(content[s+25:e].strip())["__bytecode__"]

def main():
    if len(sys.argv) < 2:
        print("Uso: runtime_launcher.exe programa.obj")
        sys.exit(1)
    
    try:
        bytecode = load_obj(sys.argv[1])
        NexoVM().run(bytecode)
    except Exception as e:
        print(f"Error en ejecución: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()