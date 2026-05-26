import os
import sys
import subprocess

def main():
    # 1. Configuración de prueba
    test_filename = "20.nx"  # <--- Cambia esto para probar otros archivos
    filepath = os.path.join("tests", test_filename)
    
    if not os.path.exists(filepath):
        print(f"Error: No se encuentra {filepath}")
        return

    print(f"--- Iniciando proceso para: {test_filename} ---")

    # 2. Ejecutar la compilación completa y build
    print("[1/2] Compilando y generando build...")
    # Llamamos a run.py para que genere los archivos en dist/
    subprocess.run([sys.executable, "run.py", "build", filepath], check=True)

    # 3. Preparar rutas
    name = os.path.splitext(test_filename)[0]
    exe_path = os.path.join("dist", name, f"{name}.exe")
    obj_path = os.path.join("dist", name, f"{name}.obj")
    bat_path = os.path.join("dist", name, "ejecutar.bat")
    
    if os.path.exists(bat_path):
        print(f"[2/2] Ejecutando: {bat_path}...\n")
        
        # A. Ejecución en la consola de desarrollo (Historial)
        print(">>> [Ejecucion de " + test_filename + "] <<<")
        subprocess.run([exe_path, obj_path])
        print("------------------------------\n")

        # B. Ejecución en ventana independiente (Simulación de usuario)
        # 'start' abre una nueva ventana y el .bat se cierra al presionar una tecla
        subprocess.run(f'start "" "{bat_path}"', shell=True)
    else:
        print(f"Error: No se pudo encontrar el lanzador en {bat_path}")



if __name__ == "__main__":
    main()