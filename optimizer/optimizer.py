# optimizer/optimizer.py
"""
NEXO Compiler — Fase 4.5: Optimizador de Bytecode
===================================================
Aplica cuatro pasadas de optimización sobre el bytecode:

  Pasada 1 — Constant Folding
    Evalúa expresiones constantes en tiempo de compilación.
    Ejemplo: PUSH 3 / PUSH 5 / ADD  →  PUSH 8

  Pasada 2 — Constant Propagation
    Si una variable tiene valor constante conocido, sustituye
    LOAD_VAR por un PUSH directo, eliminando el lookup en VM.

  Pasada 3 — Peephole Optimizer
    Elimina micro-patrones inútiles:
    · JUMP a un label que es la siguiente instrucción
    · PUSH_BOOL True  + JUMP_IF_FALSE  (nunca salta)
    · PUSH_BOOL False + JUMP_IF_FALSE  → JUMP incondicional

  Pasada 4 — Dead Code Elimination
    Análisis de alcanzabilidad; elimina instrucciones que
    ningún camino de ejecución puede alcanzar.
"""

from typing import List, Tuple, Any, Dict

# ─────────────────────────────────────────────────────────────────
# TIPOS
# ─────────────────────────────────────────────────────────────────

Instruction = tuple          # p.e. ("PUSH_INT", 5)
OptLog      = List[str]      # lista de líneas de log por pasada


# ─────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────

_LITERAL_OPS = {"PUSH_INT", "PUSH_FLOAT", "PUSH_STR", "PUSH_BOOL", "PUSH_NULL"}


def _is_literal(instr: Instruction) -> bool:
    return instr[0] in _LITERAL_OPS


def _get_value(instr: Instruction) -> Any:
    return None if instr[0] == "PUSH_NULL" else instr[1]


def _make_push(val: Any) -> Instruction:
    if val is None:                   return ("PUSH_NULL",)
    if isinstance(val, bool):         return ("PUSH_BOOL", val)   # antes de int!
    if isinstance(val, int):          return ("PUSH_INT", val)
    if isinstance(val, float):        return ("PUSH_FLOAT", val)
    if isinstance(val, str):          return ("PUSH_STR", val)
    return ("PUSH_STR", str(val))


def _eval_binary(left: Any, right: Any, op: str) -> Any:
    """Evalúa operación en compile-time. Lanza ValueError si no es posible."""
    try:
        if op == "+":
            if isinstance(left, str) or isinstance(right, str):
                return str(left if left is not None else "null") + \
                       str(right if right is not None else "null")
            return left + right
        if op == "-":  return left - right
        if op == "*":  return left * right
        if op == "/":
            if right == 0: raise ValueError("División entre cero")
            return left / right
        if op == "%":
            if right == 0: raise ValueError("Módulo cero")
            return left % right
        if op == "==": return left == right
        if op == "!=": return left != right
        if op == "<":  return left < right
        if op == ">":  return left > right
        if op == "<=": return left <= right
        if op == ">=": return left >= right
        if op == "&":  return bool(left) and bool(right)
        if op == "|":  return left if left else right
    except (TypeError, ZeroDivisionError) as e:
        raise ValueError(str(e))
    raise ValueError(f"Operador '{op}' no evaluable en compile-time")


def _eval_unary(val: Any, op: str) -> Any:
    if op == "!": return not val
    if op == "-": return -val
    raise ValueError(f"Unario '{op}' no evaluable")


# ─────────────────────────────────────────────────────────────────
# PASADA 1 — CONSTANT FOLDING
# ─────────────────────────────────────────────────────────────────

class ConstantFoldingPass:
    NAME = "Constant Folding"

    def run(self, code: List[Instruction]) -> Tuple[List[Instruction], OptLog]:
        log:     OptLog = []
        changed = True
        iters   = 0

        while changed:
            changed = False
            iters  += 1
            out:    List[Instruction] = []
            i = 0

            while i < len(code):
                instr = code[i]

                # PUSH PUSH BINARY_OP  ─────────────────────────
                if (instr[0] == "BINARY_OP"
                        and len(out) >= 2
                        and _is_literal(out[-1])
                        and _is_literal(out[-2])):
                    right = _get_value(out[-1])
                    left  = _get_value(out[-2])
                    try:
                        result = _eval_binary(left, right, instr[1])
                        out.pop(); out.pop()
                        out.append(_make_push(result))
                        log.append(f"    Fold  {left!r} {instr[1]} {right!r}  →  {result!r}")
                        changed = True
                        i += 1
                        continue
                    except ValueError:
                        pass

                # PUSH UNARY_OP  ───────────────────────────────
                if (instr[0] == "UNARY_OP"
                        and out
                        and _is_literal(out[-1])):
                    val = _get_value(out[-1])
                    try:
                        result = _eval_unary(val, instr[1])
                        out.pop()
                        out.append(_make_push(result))
                        log.append(f"    Fold  {instr[1]}{val!r}  →  {result!r}")
                        changed = True
                        i += 1
                        continue
                    except ValueError:
                        pass

                out.append(instr)
                i += 1

            code = out

        if log:
            log.insert(0, f"    Iteraciones: {iters - 1}")
        return code, log


# ─────────────────────────────────────────────────────────────────
# PASADA 2 — CONSTANT PROPAGATION
# ─────────────────────────────────────────────────────────────────

class ConstantPropagationPass:
    NAME = "Constant Propagation"

    def run(self, code: List[Instruction]) -> Tuple[List[Instruction], OptLog]:
        log:    OptLog = []
        known:  Dict   = {}    # nombre → valor literal
        killed: set    = set() # vars reasignadas (no son constantes)

        # Primera pasada: recopilar definiciones simples
        for idx, instr in enumerate(code):
            op = instr[0]
            if op in ("STORE_VAR", "STORE_CONST") and idx > 0:
                prev = code[idx - 1]
                if _is_literal(prev) and instr[1] not in killed:
                    known[instr[1]] = _get_value(prev)
            elif op in ("SET_VAR", "INC", "DEC"):
                killed.add(instr[1])
                known.pop(instr[1], None)
            elif op == "COMPOUND_OP":
                killed.add(instr[2])
                known.pop(instr[2], None)

        if not known:
            return code, log

        # Segunda pasada: sustituir LOAD_VAR de constantes conocidas
        out: List[Instruction] = []
        for instr in code:
            if instr[0] == "LOAD_VAR" and instr[1] in known:
                repl = _make_push(known[instr[1]])
                out.append(repl)
                log.append(f"    Prop  LOAD_VAR '{instr[1]}'  →  {repl}")
            else:
                out.append(instr)

        return out, log


# ─────────────────────────────────────────────────────────────────
# PASADA 3 — PEEPHOLE
# ─────────────────────────────────────────────────────────────────

class PeepholePass:
    NAME = "Peephole"

    def run(self, code: List[Instruction]) -> Tuple[List[Instruction], OptLog]:
        log:    OptLog = []
        changed = True

        while changed:
            changed = False
            out: List[Instruction] = []
            i = 0

            while i < len(code):
                cur = code[i]

                # JUMP → label inmediatamente siguiente ─────────
                if (cur[0] == "JUMP"
                        and i + 1 < len(code)
                        and code[i + 1][0] == "LABEL"
                        and code[i + 1][1] == cur[1]):
                    log.append(f"    Peep  JUMP '{cur[1]}' eliminado (label siguiente)")
                    changed = True
                    i += 1
                    continue

                # PUSH_BOOL True + JUMP_IF_FALSE ────────────────
                if (cur == ("PUSH_BOOL", True)
                        and i + 1 < len(code)
                        and code[i + 1][0] == "JUMP_IF_FALSE"):
                    log.append(f"    Peep  PUSH true + JUMP_IF_FALSE eliminados (siempre verdadero)")
                    changed = True
                    i += 2
                    continue

                # PUSH_BOOL False + JUMP_IF_FALSE → JUMP ────────
                if (cur == ("PUSH_BOOL", False)
                        and i + 1 < len(code)
                        and code[i + 1][0] == "JUMP_IF_FALSE"):
                    label = code[i + 1][1]
                    out.append(("JUMP", label))
                    log.append(f"    Peep  PUSH false + JUMP_IF_FALSE '{label}'  →  JUMP '{label}'")
                    changed = True
                    i += 2
                    continue

                out.append(cur)
                i += 1

            code = out

        return code, log


# ─────────────────────────────────────────────────────────────────
# PASADA 4 — DEAD CODE ELIMINATION
# ─────────────────────────────────────────────────────────────────

class DeadCodeEliminationPass:
    NAME = "Dead Code Elimination"

    def run(self, code: List[Instruction]) -> Tuple[List[Instruction], OptLog]:
        log: OptLog = []

        # Mapa de labels → índice
        label_ip: Dict = {}
        for i, instr in enumerate(code):
            if instr[0] == "LABEL":
                label_ip[instr[1]] = i

        # Análisis de alcanzabilidad (BFS)
        reachable: set = set()
        queue = [0]
        while queue:
            ip = queue.pop()
            if ip in reachable or ip >= len(code):
                continue
            reachable.add(ip)
            instr = code[ip]
            op    = instr[0]

            if op in ("HALT",):
                continue
            if op in ("RETURN", "BREAK", "CONTINUE"):
                continue
            if op == "JUMP":
                dest = label_ip.get(instr[1])
                if dest is not None:
                    queue.append(dest)
                continue
            if op == "JUMP_IF_FALSE":
                dest = label_ip.get(instr[1])
                if dest is not None:
                    queue.append(dest)
                queue.append(ip + 1)
                continue
            if op == "FUNC_DEF":
                # El cuerpo es alcanzable, y también la instrucción después del FUNC_DEF
                queue.append(ip + 1)
                end = label_ip.get(instr[2])
                if end is not None:
                    queue.append(end)
                continue

            queue.append(ip + 1)

        # Los LABEL siempre son alcanzables (pueden ser destino de saltos futuros)
        for i, instr in enumerate(code):
            if instr[0] == "LABEL":
                reachable.add(i)

        # Eliminar no-alcanzables
        out: List[Instruction] = []
        for i, instr in enumerate(code):
            if i in reachable:
                out.append(instr)
            else:
                log.append(f"    Dead  [{i:04d}] {instr}")

        # Eliminar LABEL duplicados
        seen_labels: set = set()
        deduped: List[Instruction] = []
        for instr in out:
            if instr[0] == "LABEL":
                if instr[1] in seen_labels:
                    log.append(f"    Dead  LABEL duplicado: '{instr[1]}'")
                    continue
                seen_labels.add(instr[1])
            deduped.append(instr)

        return deduped, log


# ─────────────────────────────────────────────────────────────────
# ORQUESTADOR
# ─────────────────────────────────────────────────────────────────

class BytecodeOptimizer:
    """
    Ejecuta las 4 pasadas de optimización y acumula el reporte.

    Uso:
        opt = BytecodeOptimizer()
        bytecode_opt, report = opt.optimize(bytecode_raw)

    El reporte es un dict:
        {
          "Constant Folding":      { "before": N, "after": M, "saved": K, "log": [...] },
          "Constant Propagation":  { ... },
          "Peephole":              { ... },
          "Dead Code Elimination": { ... },
          "__total__":             { "original": N, "final": M, "saved": K }
        }
    """

    def __init__(self):
        self._passes = [
            ConstantFoldingPass(),
            ConstantPropagationPass(),
            PeepholePass(),
            DeadCodeEliminationPass(),
        ]
        self.report: dict = {}

    def optimize(self, code: List[Instruction]) -> Tuple[List[Instruction], dict]:
        original = len(code)
        self.report = {}

        for pasada in self._passes:
            before    = len(code)
            code, log = pasada.run(code)
            after     = len(code)
            self.report[pasada.NAME] = {
                "before": before,
                "after":  after,
                "saved":  before - after,
                "log":    log,
            }

        self.report["__total__"] = {
            "original": original,
            "final":    len(code),
            "saved":    original - len(code),
        }
        return code, self.report
