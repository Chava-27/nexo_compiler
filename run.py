# run.py
"""
NEXO Compiler — Punto de entrada principal
==========================================
Invocado por nexo.bat

Modos:
    nexo archivo.nx            → compilar + ejecutar + generar debug
    nexo build archivo.nx      → compilar + generar exe distribuible
    nexo --obj archivo.obj     → ejecutar directamente desde .obj

Salidas generadas siempre:
    debug/<nombre>/dbg_<nombre>.txt       → reporte completo
    debug/<nombre>/cod_obj_<nombre>.obj   → código objeto ejecutable

Para 'build' además genera:
    dist/<nombre>/
        <nombre>.obj            → bytecode JSON para el runtime
        runtime_launcher.exe    → lanzador (si está disponible)
        ejecutar.bat            → script de lanzamiento
        README.txt              → instrucciones
"""

import sys
import os
import io
import json
import time
import shutil
import contextlib

# Asegurar que el directorio del proyecto esté en el path
_PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _PROJECT_DIR)

from lexer.lexer                   import Lexer
from parser.parser                 import Parser
from semantic.analyzer             import SemanticAnalyzer
from codegen.bytecode_generator    import BytecodeGenerator
from optimizer.optimizer           import BytecodeOptimizer
from vm.nexo_vm                    import NexoVM
from debug.debugger                import NexoDebugger


# ══════════════════════════════════════════════════════════════════
# PIPELINE DE COMPILACIÓN
# ══════════════════════════════════════════════════════════════════

def compile_file(filepath: str) -> tuple:
    """
    Ejecuta todas las fases del compilador sobre un archivo .nx.
    Retorna (bytecode, dbg) donde dbg es el objeto NexoDebugger listo.

    Si hay error en alguna fase, escribe el debug y termina el proceso.
    """
    if not os.path.exists(filepath):
        print(f"Error: no se encontró el archivo '{filepath}'")
        sys.exit(1)

    src = open(filepath, encoding="utf-8").read()
    dbg = NexoDebugger(filepath)
    dbg.set_source(src)

    # ── Fase 1: Análisis Léxico ──────────────────────────────────
    t0 = time.perf_counter()
    try:
        tokens = Lexer(src).tokenize()
        dbg.set_tokens(tokens, elapsed=time.perf_counter() - t0)
    except Exception as e:
        dbg.add_error("Análisis Léxico", str(e))
        dbg.write()
        print(f"[nexo] Error léxico: {e}")
        sys.exit(1)

    # ── Fase 2: Análisis Sintáctico ──────────────────────────────
    t0 = time.perf_counter()
    try:
        ast = Parser(tokens).parse()
        dbg.set_ast(ast, elapsed=time.perf_counter() - t0)
    except Exception as e:
        dbg.add_error("Análisis Sintáctico", str(e))
        dbg.write()
        print(f"[nexo] Error sintáctico: {e}")
        sys.exit(1)

    # ── Fase 3: Análisis Semántico ───────────────────────────────
    t0 = time.perf_counter()
    try:
        analyzer = SemanticAnalyzer()
        analyzer.analyze(ast)
        dbg.set_symbol_table(analyzer.symbol_table, elapsed=time.perf_counter() - t0)
    except Exception as e:
        dbg.add_error("Análisis Semántico", str(e))
        dbg.write()
        print(f"[nexo] Error semántico: {e}")
        sys.exit(1)

    # ── Fase 4: Generación de Código Intermedio ──────────────────
    t0 = time.perf_counter()
    try:
        bytecode_raw = BytecodeGenerator().generate(ast)
        dbg.set_bytecode_raw(bytecode_raw, elapsed=time.perf_counter() - t0)
    except Exception as e:
        dbg.add_error("Generación de Código", str(e))
        dbg.write()
        print(f"[nexo] Error en generación de código: {e}")
        sys.exit(1)

    # ── Fase 4.5: Optimización ───────────────────────────────────
    t0 = time.perf_counter()
    try:
        opt                  = BytecodeOptimizer()
        bytecode, opt_report = opt.optimize(bytecode_raw)
        dbg.set_bytecode(bytecode, opt_report=opt_report, elapsed=time.perf_counter() - t0)
    except Exception as e:
        # Si falla el optimizador usamos el bytecode sin optimizar
        dbg.add_error("Optimización (no crítico)", str(e))
        bytecode = bytecode_raw
        dbg.set_bytecode(bytecode)

    return bytecode, dbg


# ══════════════════════════════════════════════════════════════════
# MODO: EJECUTAR DESDE FUENTE (.nx)
# ══════════════════════════════════════════════════════════════════

def cmd_run(filepath: str):
    """Compila y ejecuta un .nx, generando los archivos de debug."""
    bytecode, dbg = compile_file(filepath)

    # ── Fase 5: Ejecución ────────────────────────────────────────
    t0 = time.perf_counter()
    try:
        vm         = NexoVM(trace=True)
        buf        = io.StringIO()
        with contextlib.redirect_stdout(buf):
            vm.run(bytecode)
        output  = buf.getvalue()
        elapsed = time.perf_counter() - t0

        dbg.set_output(output.splitlines(), elapsed=elapsed)
        dbg.set_exec_trace(vm.exec_trace)
        print(output, end="")

    except Exception as e:
        dbg.add_error("Ejecución (VM)", str(e))
        dbg.write()
        print(f"[nexo] Error en ejecución: {e}")
        sys.exit(1)

    # Escribir archivos de debug + .obj
    dbg.write()
    print(f"\n[nexo] Debug generado en: debug/{dbg.source_name}/")


# ══════════════════════════════════════════════════════════════════
# MODO: EJECUTAR DESDE .OBJ
# ══════════════════════════════════════════════════════════════════

def cmd_run_obj(obj_path: str):
    """Ejecuta directamente un archivo .obj sin recompilar."""
    if not os.path.exists(obj_path):
        print(f"[nexo] Error: no se encontró '{obj_path}'")
        sys.exit(1)

    with open(obj_path, encoding="utf-8") as f:
        content = f.read()

    # Buscar payload JSON
    START = "; --- BEGIN NEXO JSON ---"
    END   = "; --- END NEXO JSON ---"
    s = content.find(START)
    e = content.find(END)

    if s != -1 and e != -1:
        json_text = content[s + len(START):e].strip()
    else:
        json_text = content  # intentar como JSON puro

    try:
        data     = json.loads(json_text)
        bytecode = data["__bytecode__"]
        meta     = data.get("__nexo_meta__", {})
    except (json.JSONDecodeError, KeyError) as exc:
        print(f"[nexo] Error: el .obj no contiene bytecode válido: {exc}")
        sys.exit(1)

    print(f"[nexo] Cargando: {os.path.basename(obj_path)}")
    if meta:
        print(f"[nexo] Fuente  : {meta.get('source', '?')}")
        print(f"[nexo] Instruc.: {meta.get('instructions', len(bytecode))}")
        opt = "sí" if meta.get("optimized") else "no"
        print(f"[nexo] Optimiz.: {opt}")
    print()

    try:
        NexoVM().run(bytecode)
    except Exception as e:
        print(f"[nexo] Error en ejecución: {e}")
        sys.exit(1)


# ══════════════════════════════════════════════════════════════════
# MODO: BUILD — generar ejecutable distribuible
# ══════════════════════════════════════════════════════════════════

def cmd_build(filepath: str):
    """Compila y genera un paquete distribuible en dist/<nombre>/"""
    bytecode, dbg = compile_file(filepath)
    dbg.write()

    name = dbg.source_name
    dist_dir = os.path.join(_PROJECT_DIR, "dist", name)
    os.makedirs(dist_dir, exist_ok=True)

    # 1. Generar el .obj puro
    obj_name = f"{name}.obj"
    obj_file = os.path.join(dist_dir, obj_name)
    payload = [list(instr) for instr in bytecode]
    obj_data = {
        "__nexo_meta__": {
            "version": "1.0",
            "source": filepath,
            "generated": dbg.start_time.isoformat(),
            "instructions": len(bytecode),
            "optimized": bool(dbg.opt_report),
        },
        "__bytecode__": payload,
    }
    with open(obj_file, "w", encoding="utf-8") as f:
        json.dump(obj_data, f, ensure_ascii=False, indent=2)

    # 2. Copiar runtime_launcher.exe desde la carpeta runtime
    runtime_src = os.path.join(_PROJECT_DIR, "runtime", "dist", "runtime_launcher.exe")
    exe_name = f"{name}.exe"
    exe_dest = os.path.join(dist_dir, exe_name)
    has_exe = os.path.exists(runtime_src)
    
    if has_exe:
        shutil.copy2(runtime_src, exe_dest)
        print(f"[nexo] Ejecutable copiado desde: {runtime_src}")
    else:
        print(f"[!] Aviso: No se encontró el ejecutable en {runtime_src}")

    # 3. Generar script .bat lanzador
    #bat_path = os.path.join(dist_dir, "ejecutar.bat")
    #bat_content = f"@echo off\necho Ejecutando {name}...\n{exe_name} {obj_name}\npause"
    #with open(bat_path, "w", encoding="utf-8", newline="\r\n") as f:
    #    f.write(bat_content)

    # 3. Generar script .bat lanzador (Mejorado)
    #bat_path = os.path.join(dist_dir, "ejecutar.bat")
    # %~dp0 es la carpeta donde vive el archivo .bat
    #bat_content = (
    #    f"@echo off\n"
    #    f"echo Ejecutando {name}...\n"
    #    f"cd /d \"%~dp0\"\n"
    #    f"call \"{exe_name}\" {obj_name}\n"
    #    f"pause"
    #)
    #with open(bat_path, "w", encoding="utf-8", newline="\r\n") as f:
    #    f.write(bat_content)

    # 3. Generar script .bat lanzador (Versión que se cierra sola)
    bat_path = os.path.join(dist_dir, "ejecutar.bat")
    # 'pause >nul' oculta el mensaje de "Presione una tecla..."
    # 'exit' cierra la ventana inmediatamente después
    bat_content = (
        f"@echo off\n"
        f"echo Ejecutando {name}...\n"
        f"cd /d \"%~dp0\"\n"
        f"call \"{exe_name}\" {obj_name}\n"
        f"echo.\n"
        f"echo Presione cualquier tecla para cerrar...\n"
        f"pause >nul\n"
        f"exit"
    )
    with open(bat_path, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(bat_content)

    print(f"\n[nexo] Build completado en: dist/{name}/")

# ══════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════

def main():
    args = sys.argv[1:]

    if not args:
        print("NEXO Compiler — Lenguajes y Autómatas II")
        print("")
        print("Uso:")
        print("  nexo archivo.nx           → compilar, ejecutar y generar debug")
        print("  nexo build archivo.nx     → compilar y generar exe distribuible")
        print("  nexo --obj archivo.obj    → ejecutar directamente desde .obj")
        sys.exit(0)

    # nexo --obj archivo.obj
    if args[0] == "--obj":
        if len(args) < 2:
            print("Error: especifica el archivo .obj")
            sys.exit(1)
        cmd_run_obj(args[1])

    # nexo build archivo.nx
    elif args[0] == "build":
        if len(args) < 2:
            print("Error: especifica el archivo .nx")
            sys.exit(1)
        cmd_build(args[1])

    # nexo archivo.nx
    else:
        cmd_run(args[0])


if __name__ == "__main__":
    main()
