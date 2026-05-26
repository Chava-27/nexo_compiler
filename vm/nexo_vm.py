# vm/nexo_vm.py


class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass


class NexoVM:
    """
    Máquina virtual de pila del lenguaje NEXO.
    Ejecuta el bytecode generado por BytecodeGenerator.
    """

    def __init__(self, trace: bool = False):
        self.stack          = []
        self.variables      = {}
        # Traza de ejecución (activada con trace=True)
        self._trace_enabled = trace
        self.exec_trace     = []
        self._step_count    = 0
        self.constants      = {}
        self.ip             = 0
        self.running        = True
        self.labels         = {}
        self._loop_end_stack = []   # pila de labels de fin de loop (para break/continue)
        self._call_stack    = []    # pila de retorno de funciones: (ip_retorno, variables)
        self._functions     = {}    # nombre -> (ip_inicio, [params])

    # ----------------------------------------------------------
    # EJECUCIÓN PRINCIPAL
    # ----------------------------------------------------------

    def run(self, instructions):
        self._resolve_labels(instructions)
        self.ip = 0
        while self.ip < len(instructions) and self.running:
            self._step(instructions)

    def _step(self, instructions):
        instr = instructions[self.ip]
        op    = instr[0]
        _ip_before = self.ip
        _stack_before = list(self.stack) if self._trace_enabled else None

        # ---------- STACK PUSH ----------
        if op == "PUSH_INT":
            self.stack.append(instr[1])
        elif op == "PUSH_FLOAT":
            self.stack.append(instr[1])
        elif op == "PUSH_STR":
            self.stack.append(instr[1])
        elif op == "PUSH_BOOL":
            self.stack.append(instr[1])
        elif op == "PUSH_NULL":
            self.stack.append(None)
        elif op == "POP":
            if self.stack:
                self.stack.pop()
            self.ip += 1
            return

        # ---------- VARIABLES ----------
        elif op == "LOAD_VAR":
            name = instr[1]
            if name in self.variables:
                self.stack.append(self.variables[name])
            elif name in self.constants:
                self.stack.append(self.constants[name])
            else:
                raise NameError(f"Variable '{name}' no definida")

        elif op == "STORE_VAR":
            self.variables[instr[1]] = self.stack.pop()

        elif op == "STORE_CONST":
            self.constants[instr[1]] = self.stack.pop()

        elif op == "SET_VAR":
            name  = instr[1]
            value = self.stack.pop()
            if name in self.constants:
                raise Exception(f"No se puede modificar la constante '{name}'")
            if name not in self.variables:
                raise NameError(f"Variable '{name}' no definida")
            self.variables[name] = value

        elif op == "INC":
            name = instr[1]
            if name in self.variables:
                self.variables[name] += 1
            else:
                raise NameError(f"Variable '{name}' no definida")

        elif op == "DEC":
            name = instr[1]
            if name in self.variables:
                self.variables[name] -= 1
            else:
                raise NameError(f"Variable '{name}' no definida")

        elif op == "COMPOUND_OP":
            op_char = instr[1]
            name    = instr[2]
            value   = self.stack.pop()
            if name not in self.variables:
                raise NameError(f"Variable '{name}' no definida")
            cur = self.variables[name]
            if   op_char == "+": self.variables[name] = cur + value
            elif op_char == "-": self.variables[name] = cur - value
            elif op_char == "*": self.variables[name] = cur * value
            elif op_char == "/":
                if value == 0: raise ZeroDivisionError("División entre cero")
                self.variables[name] = cur / value
            else:
                raise Exception(f"Operador compuesto no soportado: {op_char}")

        # ---------- I/O ----------
        elif op == "PRINT":
            val = self.stack.pop()
            print(self._fmt(val))

        elif op == "PRINTF":
            count = instr[1]
            args  = [self.stack.pop() for _ in range(count)][::-1]
            print(*[self._fmt(a) for a in args])

        # ---------- OPERACIONES ----------
        elif op == "BINARY_OP":
            right = self.stack.pop()
            left  = self.stack.pop()
            self.stack.append(self._binary_op(left, right, instr[1]))

        elif op == "UNARY_OP":
            value = self.stack.pop()
            self.stack.append(self._unary_op(value, instr[1]))

        # ---------- LOOPS ----------
        elif op == "LOOP_BEGIN":
            self._loop_end_stack.append(instr[1])
            self.ip += 1
            return

        elif op == "LOOP_END":
            if self._loop_end_stack:
                self._loop_end_stack.pop()
            self.ip += 1
            return

        elif op == "BREAK":
            if not self._loop_end_stack:
                raise Exception("'break' fuera de un ciclo")
            end_label = self._loop_end_stack[-1]
            self.ip = self.labels[end_label]
            return

        elif op == "CONTINUE":
            if not self._loop_end_stack:
                raise Exception("'continue' fuera de un ciclo")
            end_label   = self._loop_end_stack[-1]
            start_label = end_label.replace("FOR_END", "FOR_START")
            self.ip = self.labels[start_label]
            return

        # ---------- SALTOS ----------
        elif op == "JUMP":
            self.ip = self.labels[instr[1]]
            return

        elif op == "JUMP_IF_FALSE":
            condition = self.stack.pop()
            if not condition:
                self.ip = self.labels[instr[1]]
                return
            self.ip += 1
            return

        elif op == "LABEL":
            pass  # no-op, ya resuelta en _resolve_labels

        # ---------- FUNCIONES ----------
        elif op == "FUNC_DEF":
            func_name  = instr[1]
            end_label  = instr[2]
            params     = instr[3]
            self._functions[func_name] = (self.ip + 1, params)
            self.ip = self.labels[end_label]
            return

        elif op == "CALL_FUNC":
            func_name = instr[1]
            arg_count = instr[2]
            if func_name not in self._functions:
                raise Exception(f"Función '{func_name}' no definida")
            func_ip, params = self._functions[func_name]
            if arg_count != len(params):
                raise Exception(
                    f"La función '{func_name}' esperaba "
                    f"{len(params)} argumentos pero recibió "
                    f"{arg_count}"
                )
            args = [self.stack.pop() for _ in range(arg_count)][::-1]
            
            self._call_stack.append(
                (self.ip + 1, dict(self.variables), list(self._loop_end_stack))
            )

            new_scope = dict(self.variables)

            for param, val in zip(params, args):
                new_scope[param] = val

            self.variables = new_scope

            for param, val in zip(params, args):
                self.variables[param] = val
            self._loop_end_stack = []
            self.ip = func_ip
            return

        elif op == "RETURN":
            val = self.stack.pop() if self.stack else None
            if self._call_stack:
                ret_ip, prev_vars, prev_loops = self._call_stack.pop()
                self.variables       = prev_vars
                self._loop_end_stack = prev_loops
                self.ip              = ret_ip
                self.stack.append(val)
            else:
                self.running = False
            return

        # ---------- TRY/CATCH (básico) ----------
        elif op in ("TRY_START", "TRY_END", "CATCH_START", "CATCH_END"):
            pass

        # ---------- HALT ----------
        elif op == "HALT":
            self.running = False
            self.ip += 1
            return

        self.ip += 1

        # Registrar traza si está habilitada
        if self._trace_enabled:
            self._step_count += 1
            self.exec_trace.append({
                "step":         self._step_count,
                "ip":           _ip_before,
                "instr":        instr,
                "stack_before": _stack_before,
                "stack_after":  list(self.stack),
                "variables":    dict(self.variables),
            })

    # ----------------------------------------------------------
    # LABELS
    # ----------------------------------------------------------

    def _resolve_labels(self, instructions):
        self.labels = {}
        for i, instr in enumerate(instructions):
            if instr[0] == "LABEL":
                self.labels[instr[1]] = i

    # ----------------------------------------------------------
    # FORMATO DE VALORES
    # ----------------------------------------------------------

    def _fmt(self, val):
        """Formatea un valor para impresión al estilo NEXO."""
        if val is True:  return "true"
        if val is False: return "false"
        if val is None:  return "null"
        return val

    # ----------------------------------------------------------
    # OPERACIONES
    # ----------------------------------------------------------

    def _binary_op(self, left, right, op):
        if op == "+":
            if isinstance(left, str) or isinstance(right, str):
                return str(self._fmt(left)) + str(self._fmt(right))
            return left + right
        if op == "-":  return left - right
        if op == "*":  return left * right
        if op == "/":
            if right == 0: raise ZeroDivisionError("División entre cero")
            return left / right
        if op == "%":  return left % right
        if op == "==": return left == right
        if op == "!=": return left != right
        if op == "<":  return left < right
        if op == ">":  return left > right
        if op == "<=": return left <= right
        if op == ">=": return left >= right
        if op == "&":  return bool(left) and bool(right)
        if op == "|":  return left if left else right
        raise Exception(f"Operador no soportado: {op}")

    def _unary_op(self, value, op):
        if op == "!": return not value
        if op == "-": return -value
        raise Exception(f"Operador unario no soportado: {op}")
