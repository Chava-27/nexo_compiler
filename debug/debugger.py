# debug/debugger.py
"""
NEXO Compiler — Módulo de Debug detallado
==========================================
Por cada archivo compilado genera una carpeta:
  debug/<nombre>/
    ├── dbg_<nombre>.txt        → reporte completo de todas las fases
    └── cod_obj_<nombre>.obj    → código objeto EJECUTABLE (JSON + ensamblador)

El .obj usa formato dual:
  · Cabecera legible (comentarios con ;)
  · Sección .data y .code anotadas
  · Payload JSON al final que el runtime puede cargar y ejecutar directamente
"""

import os
import json
import datetime
from typing import List, Any


class NexoDebugger:

    def __init__(self, source_path: str):
        self.source_path  = os.path.abspath(source_path)
        self.source_name  = os.path.splitext(os.path.basename(source_path))[0]
        self.source_code  = ""
        self.tokens       = []
        self.ast          = None
        self.symbol_table = None
        self.bytecode_raw = []      # antes de optimizar
        self.bytecode     = []      # después de optimizar (lo que ejecuta la VM)
        self.opt_report   = {}
        self.output_lines = []
        self.errors       = []
        self.phases_passed = []
        self.phase_times   = {}
        self.exec_trace    = []
        self.start_time    = datetime.datetime.now()

        # Carpeta de salida: siempre debug/<nombre>/ relativo al proyecto
        base_dir      = os.path.dirname(os.path.abspath(__file__))
        self.out_dir  = os.path.join(base_dir, self.source_name)
        os.makedirs(self.out_dir, exist_ok=True)

        self.dbg_path = os.path.join(self.out_dir, f"dbg_{self.source_name}.txt")
        self.obj_path = os.path.join(self.out_dir, f"cod_obj_{self.source_name}.obj")

    # ──────────────────────────────────────────────────────────────
    # REGISTRO
    # ──────────────────────────────────────────────────────────────

    def set_source(self, code: str):
        self.source_code = code

    def set_tokens(self, tokens: list, elapsed: float = 0.0):
        self.tokens = tokens
        self.phases_passed.append("Análisis Léxico")
        self.phase_times["Análisis Léxico"] = elapsed

    def set_ast(self, ast, elapsed: float = 0.0):
        self.ast = ast
        self.phases_passed.append("Análisis Sintáctico")
        self.phase_times["Análisis Sintáctico"] = elapsed

    def set_symbol_table(self, st, elapsed: float = 0.0):
        self.symbol_table = st
        self.phases_passed.append("Análisis Semántico")
        self.phase_times["Análisis Semántico"] = elapsed

    def set_bytecode_raw(self, bytecode: list, elapsed: float = 0.0):
        self.bytecode_raw = bytecode
        self.phases_passed.append("Generación de Código Intermedio")
        self.phase_times["Generación de Código Intermedio"] = elapsed

    def set_bytecode(self, bytecode: list, opt_report: dict = None, elapsed: float = 0.0):
        self.bytecode   = bytecode
        self.opt_report = opt_report or {}
        if opt_report:
            self.phases_passed.append("Optimización de Bytecode")
            self.phase_times["Optimización de Bytecode"] = elapsed

    def set_output(self, lines: list, elapsed: float = 0.0):
        self.output_lines = lines
        self.phases_passed.append("Ejecución (VM)")
        self.phase_times["Ejecución (VM)"] = elapsed

    def set_exec_trace(self, trace: list):
        self.exec_trace = trace

    def add_error(self, phase: str, error: str):
        self.errors.append((phase, error))

    # ──────────────────────────────────────────────────────────────
    # ESCRIBIR ARCHIVOS
    # ──────────────────────────────────────────────────────────────

    def write(self):
        self._write_dbg()
        self._write_obj()

    # ──────────────────────────────────────────────────────────────
    # REPORTE DE DEBUG  (.txt)
    # ──────────────────────────────────────────────────────────────

    def _sep(self, title="", width=68):
        if title:
            pad  = max(0, width - len(title) - 4)
            l    = pad // 2
            r    = pad - l
            return f"\n{'=' * l}[ {title} ]{'=' * r}\n"
        return "=" * width

    def _write_dbg(self):
        end_time = datetime.datetime.now()
        total_s  = (end_time - self.start_time).total_seconds()
        lines    = []
        a        = lines.append

        # ENCABEZADO
        a(self._sep())
        a("  NEXO COMPILER  —  REPORTE DE DEBUG COMPLETO")
        a(self._sep())
        a(f"  Fecha     : {self.start_time.strftime('%Y-%m-%d  %H:%M:%S')}")
        a(f"  Archivo   : {self.source_path}")
        a(f"  Tiempo    : {total_s * 1000:.2f} ms  ({total_s:.4f} s)")
        a(f"  Estado    : {'✘  ERROR' if self.errors else '✔  COMPILACIÓN EXITOSA'}")
        a(self._sep())

        # FASES
        a(self._sep("RESUMEN DE FASES"))
        all_phases = [
            "Análisis Léxico",
            "Análisis Sintáctico",
            "Análisis Semántico",
            "Generación de Código Intermedio",
            "Optimización de Bytecode",
            "Ejecución (VM)",
        ]
        for ph in all_phases:
            ok  = ph in self.phases_passed
            sym = "✔" if ok else "✘"
            t   = f"  ({self.phase_times[ph]*1000:.2f} ms)" if ph in self.phase_times else ""
            a(f"  [{sym}] {ph:<38}{t}")

        # CÓDIGO FUENTE
        a(self._sep("CÓDIGO FUENTE"))
        src_lines = self.source_code.splitlines()
        a(f"  Líneas totales: {len(src_lines)}")
        a("")
        for i, line in enumerate(src_lines, 1):
            a(f"  {i:4d} │ {line}")

        # ── FASE 1: LÉXICO ────────────────────────────────────────
        a(self._sep("FASE 1 — ANÁLISIS LÉXICO"))
        a(f"  Total de tokens: {len(self.tokens)}")

        # Distribución de tipos
        hist: dict = {}
        for tok in self.tokens:
            hist[tok.type.name] = hist.get(tok.type.name, 0) + 1
        a("")
        a("  Distribución de tipos de token:")
        for tname, cnt in sorted(hist.items(), key=lambda x: -x[1]):
            bar = "█" * min(cnt, 25)
            a(f"    {tname:<22} {cnt:>4}  {bar}")

        a("")
        a(f"  {'#':<5} {'TIPO':<22} {'LEXEMA':<22} {'VALOR':<18} {'LÍN':<5} COL")
        a(f"  {'─'*5} {'─'*22} {'─'*22} {'─'*18} {'─'*5} {'─'*5}")
        for i, tok in enumerate(self.tokens):
            tipo   = tok.type.name
            lexema = repr(tok.lexeme)[:21]
            valor  = (repr(tok.value)[:17] if tok.value is not None else "—")
            a(f"  {i:<5} {tipo:<22} {lexema:<22} {valor:<18} {tok.line:<5} {tok.column}")

        # ── FASE 2: AST ───────────────────────────────────────────
        a(self._sep("FASE 2 — ANÁLISIS SINTÁCTICO (AST)"))
        if self.ast:
            stats = self._ast_stats(self.ast)
            a(f"  Nodos totales    : {stats['total']}")
            a(f"  Profundidad máx. : {stats['depth']}")
            a(f"  Tipos de nodo:")
            for ntype, cnt in sorted(stats['types'].items(), key=lambda x: -x[1]):
                a(f"    {ntype:<35} {cnt}")
            a("")
            a("  Árbol sintáctico:")
            a(self._format_ast(self.ast, indent=2))
        else:
            a("  (no generado)")

        # ── FASE 3: SEMÁNTICO ─────────────────────────────────────
        a(self._sep("FASE 3 — ANÁLISIS SEMÁNTICO (TABLA DE SÍMBOLOS)"))
        if self.symbol_table:
            a(self._format_symbol_table(self.symbol_table))
        else:
            a("  (no generada)")

        # ── FASE 4: BYTECODE CRUDO ────────────────────────────────
        raw = self.bytecode_raw or self.bytecode
        a(self._sep("FASE 4 — CÓDIGO INTERMEDIO (antes de optimizar)"))
        a(f"  Instrucciones: {len(raw)}")
        a("")
        a(f"  {'IP':<6} {'OPERACIÓN':<22} OPERANDOS  /  NOTA")
        a(f"  {'─'*6} {'─'*22} {'─'*40}")
        for i, instr in enumerate(raw):
            self._fmt_instr(a, i, instr)

        # ── FASE 4.5: OPTIMIZADOR ─────────────────────────────────
        if self.opt_report:
            a(self._sep("FASE 4.5 — OPTIMIZACIÓN DE BYTECODE"))
            tot = self.opt_report.get("__total__", {})
            orig  = tot.get("original", len(raw))
            final = tot.get("final",    len(self.bytecode))
            saved = tot.get("saved",    orig - final)
            pct   = (saved / orig * 100) if orig > 0 else 0
            a(f"  Instrucciones originales : {orig}")
            a(f"  Instrucciones finales    : {final}")
            a(f"  Instrucciones eliminadas : {saved}  ({pct:.1f}% reducción)")
            a("")
            for pname, info in self.opt_report.items():
                if pname == "__total__":
                    continue
                bef = info.get("before", 0)
                aft = info.get("after",  0)
                sv  = info.get("saved",  0)
                log = info.get("log",    [])
                a(f"  ┌── Pasada: {pname}")
                a(f"  │   Instrucciones: {bef}  →  {aft}  ({sv} eliminadas)")
                if log:
                    a("  │   Cambios:")
                    for line in log:
                        a(f"  │   {line}")
                else:
                    a("  │   (sin cambios en esta pasada)")
                a(f"  └{'─'*55}")
                a("")

            a(f"  Bytecode optimizado ({len(self.bytecode)} instrucciones):")
            a("")
            a(f"  {'IP':<6} {'OPERACIÓN':<22} OPERANDOS  /  NOTA")
            a(f"  {'─'*6} {'─'*22} {'─'*40}")
            for i, instr in enumerate(self.bytecode):
                self._fmt_instr(a, i, instr)
        else:
            a(self._sep("BYTECODE FINAL (sin fase de optimización)"))
            for i, instr in enumerate(self.bytecode):
                self._fmt_instr(a, i, instr)

        # ── TABLA DE LABELS ────────────────────────────────────────
        a(self._sep("TABLA DE LABELS (JUMP TARGETS)"))
        a(f"  {'LABEL':<32} IP DESTINO")
        a(f"  {'─'*32} {'─'*10}")
        for i, instr in enumerate(self.bytecode):
            if instr[0] == "LABEL":
                a(f"  {instr[1]:<32} {i}")

        # ── TRAZA DE EJECUCIÓN ─────────────────────────────────────
        a(self._sep("FASE 5 — TRAZA DE EJECUCIÓN"))
        MAX_TRACE = 150
        if self.exec_trace:
            shown = self.exec_trace[:MAX_TRACE]
            if len(self.exec_trace) > MAX_TRACE:
                a(f"  (mostrando {MAX_TRACE} de {len(self.exec_trace)} pasos)")
            a("")
            a(f"  {'PASO':<5} {'IP':<5} {'INSTRUCCIÓN':<28} {'STACK ANTES':<28} STACK DESPUÉS")
            a(f"  {'─'*5} {'─'*5} {'─'*28} {'─'*28} {'─'*28}")
            for e in shown:
                step = e.get("step", "?")
                ip   = e.get("ip",   "?")
                ins  = e.get("instr", ("?",))
                sb   = e.get("stack_before", [])
                sa   = e.get("stack_after",  [])
                ins_s = ins[0] + ((" " + " ".join(str(x) for x in ins[1:])) if len(ins) > 1 else "")
                sb_s  = str([self._fv(v) for v in sb[-3:]])
                sa_s  = str([self._fv(v) for v in sa[-3:]])
                a(f"  {step:<5} {ip:<5} {ins_s:<28} {sb_s:<28} {sa_s}")
        else:
            a("  (traza no disponible)")

        # ── RESULTADO ──────────────────────────────────────────────
        a(self._sep("RESULTADO DE EJECUCIÓN"))
        if self.output_lines:
            a(f"  Líneas producidas: {len(self.output_lines)}")
            a("")
            for line in self.output_lines:
                a(f"  ▶  {line}")
        else:
            a("  (sin salida en stdout)")

        # ── ERRORES ────────────────────────────────────────────────
        a(self._sep("ERRORES"))
        if self.errors:
            for phase, err in self.errors:
                a(f"  ✘ [{phase}]  {err}")
        else:
            a("  ✔ Sin errores detectados.")

        a("")
        a(self._sep())
        a("  FIN DEL REPORTE  —  NEXO Compiler  —  Lenguajes y Autómatas II")
        a(self._sep())

        with open(self.dbg_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

    def _fmt_instr(self, a, ip: int, instr: tuple):
        op = instr[0]
        if op == "LABEL":
            a(f"\n  {instr[1]}:")
            return
        if op == "HALT":
            a(f"  {ip:<6} {'HALT':<22}  ; fin de programa")
            return
        ops  = "  ".join(repr(x) if isinstance(x, str) else str(x) for x in instr[1:])
        note = self._instr_note(instr)
        a(f"  {ip:<6} {op:<22} {ops:<30} {note}")

    def _instr_note(self, instr: tuple) -> str:
        op = instr[0]
        notes = {
            "PUSH_INT":    lambda i: f"; entero {i[1]}",
            "PUSH_FLOAT":  lambda i: f"; flotante {i[1]}",
            "PUSH_STR":    lambda i: f"; cadena {i[1]!r}",
            "PUSH_BOOL":   lambda i: f"; {'true' if i[1] else 'false'}",
            "PUSH_NULL":   lambda i: "; null",
            "LOAD_VAR":    lambda i: f"; cargar '{i[1]}'",
            "STORE_VAR":   lambda i: f"; declarar var '{i[1]}'",
            "STORE_CONST": lambda i: f"; declarar const '{i[1]}'",
            "SET_VAR":     lambda i: f"; asignar a '{i[1]}'",
            "INC":         lambda i: f"; {i[1]}++",
            "DEC":         lambda i: f"; {i[1]}--",
            "BINARY_OP":   lambda i: f"; operación '{i[1]}'",
            "UNARY_OP":    lambda i: f"; unario '{i[1]}'",
            "PRINT":       lambda i: "; imprimir tope del stack",
            "PRINTF":      lambda i: f"; imprimir {i[1]} valores",
            "JUMP":        lambda i: f"; saltar a '{i[1]}'",
            "JUMP_IF_FALSE": lambda i: f"; si falso → '{i[1]}'",
            "CALL_FUNC":   lambda i: f"; llamar '{i[1]}' ({i[2]} args)",
            "RETURN":      lambda i: "; retornar",
            "FUNC_DEF":    lambda i: f"; definir función '{i[1]}'",
            "LOOP_BEGIN":  lambda i: f"; inicio loop",
            "LOOP_END":    lambda i: "; fin loop",
            "BREAK":       lambda i: "; break",
            "CONTINUE":    lambda i: "; continue",
            "COMPOUND_OP": lambda i: f"; {i[2]} {i[1]}= ...",
        }
        fn = notes.get(op)
        return fn(instr) if fn else ""

    def _fv(self, v) -> str:
        if v is True:  return "true"
        if v is False: return "false"
        if v is None:  return "null"
        s = repr(v)
        return s[:10] + "…" if len(s) > 11 else s

    # ──────────────────────────────────────────────────────────────
    # CÓDIGO OBJETO EJECUTABLE  (.obj)
    # ──────────────────────────────────────────────────────────────

    def _write_obj(self):
        """
        Genera el .obj con DOS secciones:

        1. Sección legible (comentarios + asm nexo)  — para el reporte
        2. Bloque JSON ejecutable al final            — para el runtime

        Para ejecutar directamente:
            runtime_launcher.exe debug/<name>/cod_obj_<name>.obj
        """
        lines = []
        a     = lines.append
        bc    = self.bytecode if self.bytecode else self.bytecode_raw

        # ── CABECERA ──
        a("; " + "=" * 64)
        a(";  NEXO OBJECT CODE  —  Formato ejecutable")
        a("; " + "=" * 64)
        a(f"; Fuente   : {self.source_path}")
        a(f"; Generado : {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        a(f"; Instruc. : {len(bc)}")
        tot = self.opt_report.get("__total__", {})
        if tot:
            a(f"; Optimiz. : {tot.get('saved', 0)} instrucciones eliminadas "
              f"({tot.get('original', 0)} → {tot.get('final', 0)})")
        a(";")
        a("; Para ejecutar este archivo:")
        a(";   runtime_launcher.exe cod_obj_<nombre>.obj")
        a("; " + "=" * 64)
        a("")

        # ── SECCIÓN .data ──
        a(".data")
        consts = {}
        for idx, instr in enumerate(bc):
            if instr[0] in ("STORE_VAR", "STORE_CONST") and idx > 0:
                prev = bc[idx - 1]
                if prev[0] in ("PUSH_INT", "PUSH_FLOAT", "PUSH_STR", "PUSH_BOOL"):
                    tag = "const" if instr[0] == "STORE_CONST" else "var  "
                    consts[instr[1]] = (tag, prev[1])
        if consts:
            for name, (tag, val) in consts.items():
                a(f"    {tag}  {name:<20} = {val!r}")
        else:
            a("    ; (variables definidas en ejecución)")
        a("")

        # ── SECCIÓN .code ──
        a(".code")
        a(f"    ; {len(bc)} instrucciones")
        a("")
        for i, instr in enumerate(bc):
            op = instr[0]
            if op == "LABEL":
                a(f"\n{instr[1]}:")
                continue
            if op == "HALT":
                a(f"    {i:04d}  HALT")
                continue
            ops  = "  ".join(repr(x) if isinstance(x, str) else str(x) for x in instr[1:])
            note = self._instr_note(instr)
            pad  = max(1, 36 - len(ops))
            a(f"    {i:04d}  {op:<20} {ops}{' ' * pad}{note}")

        a("")
        a("; " + "=" * 64)
        a("; NEXO EXECUTABLE PAYLOAD — JSON ejecutable por el runtime")
        a("; runtime_launcher.exe lee esta sección automáticamente")
        a("; " + "=" * 64)

        # ── PAYLOAD JSON ──
        payload = [list(instr) for instr in bc]
        obj_data = {
            "__nexo_meta__": {
                "version":   "1.0",
                "source":    self.source_path,
                "generated": self.start_time.isoformat(),
                "instructions": len(bc),
                "optimized": bool(self.opt_report),
            },
            "__bytecode__": payload,
        }

        a("")
        a("; --- BEGIN NEXO JSON ---")
        a(json.dumps(obj_data, ensure_ascii=False, indent=2))
        a("; --- END NEXO JSON ---")
        a("")
        a("; " + "=" * 64)
        a("; FIN DEL CÓDIGO OBJETO")
        a("; " + "=" * 64)

        with open(self.obj_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

    # ──────────────────────────────────────────────────────────────
    # HELPERS: AST y tabla de símbolos
    # ──────────────────────────────────────────────────────────────

    def _ast_stats(self, node, depth=0) -> dict:
        s = {"total": 0, "depth": depth, "types": {}}
        def walk(n, d):
            s["total"] += 1
            s["depth"]  = max(s["depth"], d)
            t = type(n).__name__
            s["types"][t] = s["types"].get(t, 0) + 1
            if hasattr(n, "__dataclass_fields__"):
                for field in n.__dataclass_fields__:
                    val = getattr(n, field)
                    if isinstance(val, list):
                        for item in val:
                            if hasattr(item, "__dataclass_fields__"):
                                walk(item, d + 1)
                    elif hasattr(val, "__dataclass_fields__"):
                        walk(val, d + 1)
        walk(node, depth)
        return s

    def _format_ast(self, node, indent=0) -> str:
        prefix = " " * indent
        lines  = []
        if hasattr(node, "__dataclass_fields__"):
            lines.append(f"{prefix}◆ {type(node).__name__}")
            fields = list(node.__dataclass_fields__.keys())
            for fi, field in enumerate(fields):
                val  = getattr(node, field)
                icon = "└─" if fi == len(fields) - 1 else "├─"
                cpfx = prefix + ("   " if fi == len(fields) - 1 else "│  ")
                if isinstance(val, list):
                    lines.append(f"{prefix}{icon} {field}: [{len(val)} items]")
                    for ii, item in enumerate(val):
                        iicon = "└─" if ii == len(val) - 1 else "├─"
                        if hasattr(item, "__dataclass_fields__"):
                            sub = self._format_ast(item, len(cpfx) + 3)
                            lines.append(f"{cpfx}{iicon}{sub.strip()}")
                        else:
                            lines.append(f"{cpfx}{iicon}{repr(item)}")
                elif hasattr(val, "__dataclass_fields__"):
                    lines.append(f"{prefix}{icon} {field}:")
                    lines.append(self._format_ast(val, indent + 4))
                else:
                    lines.append(f"{prefix}{icon} {field}: {repr(val)}")
        else:
            lines.append(f"{prefix}{repr(node)}")
        return "\n".join(lines)

    def _format_symbol_table(self, st) -> str:
        lines = []
        for scope_i, scope in enumerate(st.scopes):
            label = "global" if scope_i == 0 else f"local {scope_i}"
            lines.append(f"  ┌── Scope {scope_i} ({label})")
            if not scope:
                lines.append("  │   (vacío)")
            else:
                lines.append(f"  │   {'NOMBRE':<20} {'TIPO':<12} {'VALOR':<20} CONST")
                lines.append(f"  │   {'─'*20} {'─'*12} {'─'*20} {'─'*6}")
                for name, sym in scope.items():
                    val   = repr(sym.value)[:18] if sym.value is not None else "null"
                    const = "✔ sí" if sym.is_const else "no"
                    lines.append(f"  │   {name:<20} {sym.type:<12} {val:<20} {const}")
            lines.append("  └" + "─" * 56)
        return "\n".join(lines)
