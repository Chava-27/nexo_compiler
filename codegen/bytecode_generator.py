# codegen/bytecode_generator.py

from typing import List
from nexo_ast.nodes import *


class BytecodeGenerator:
    """
    Generador de código intermedio (bytecode) para NEXO.
    Convierte el AST en instrucciones para la máquina virtual.
    """

    def __init__(self):
        self.instructions: List[tuple] = []
        self._label_counter = 0

    def _new_label(self, name: str) -> str:
        self._label_counter += 1
        return f"{name}_{self._label_counter}"

    def generate(self, node: ProgramNode) -> List[tuple]:
        for stmt in node.statements:
            self._emit(stmt)
        self.instructions.append(("HALT",))
        return self.instructions

    # ----------------------------------------------------------
    # STATEMENTS
    # ----------------------------------------------------------

    def _emit(self, node: StatementNode):
        if isinstance(node, PrintNode):
            self._emit_expr(node.expression)
            self.instructions.append(("PRINT",))

        elif isinstance(node, PrintFNode):
            for arg in node.arguments:
                self._emit_expr(arg)
            self.instructions.append(("PRINTF", len(node.arguments)))

        elif isinstance(node, VariableDeclarationNode):
            for var in node.variables:
                if var.value:
                    self._emit_expr(var.value)
                else:
                    self.instructions.append(("PUSH_NULL",))
                self.instructions.append(("STORE_VAR", var.name))

        elif isinstance(node, ConstantDeclarationNode):
            for const in node.constants:
                if const.value:
                    self._emit_expr(const.value)
                else:
                    self.instructions.append(("PUSH_NULL",))
                self.instructions.append(("STORE_CONST", const.name))

        elif isinstance(node, AssignmentNode):
            self._emit_expr(node.value)
            self.instructions.append(("SET_VAR", node.target.name))

        elif isinstance(node, CompoundAssignmentNode):
            self._emit_expr(node.value)
            self.instructions.append(("COMPOUND_OP", node.operator, node.target.name))

        elif isinstance(node, IncrementNode):
            self.instructions.append(("INC", node.target.name))

        elif isinstance(node, DecrementNode):
            self.instructions.append(("DEC", node.target.name))

        elif isinstance(node, BreakNode):
            self.instructions.append(("BREAK",))

        elif isinstance(node, ContinueNode):
            self.instructions.append(("CONTINUE",))

        elif isinstance(node, IfNode):
            self._emit_if(node)

        elif isinstance(node, SwitchNode):
            self._emit_switch(node)

        elif isinstance(node, ForNode):
            self._emit_for(node)

        elif isinstance(node, FunctionDeclarationNode):
            self._emit_func(node)

        elif isinstance(node, FunctionCallNode):
            for arg in node.arguments:
                self._emit_expr(arg)
            self.instructions.append(("CALL_FUNC", node.name, len(node.arguments), []))

        elif isinstance(node, ReturnNode):
            if node.value:
                self._emit_expr(node.value)
            else:
                self.instructions.append(("PUSH_NULL",))
            self.instructions.append(("RETURN",))

        elif isinstance(node, TryCatchNode):
            self.instructions.append(("TRY_START",))
            for stmt in node.try_body:
                self._emit(stmt)
            self.instructions.append(("TRY_END",))
            self.instructions.append(("CATCH_START", node.error_name))
            for stmt in node.catch_body:
                self._emit(stmt)
            self.instructions.append(("CATCH_END",))

    # ----------------------------------------------------------
    # EXPRESIONES
    # ----------------------------------------------------------

    def _emit_expr(self, node: ExpressionNode):
        if isinstance(node, IntegerNode):
            self.instructions.append(("PUSH_INT", node.value))
        elif isinstance(node, FloatNode):
            self.instructions.append(("PUSH_FLOAT", node.value))
        elif isinstance(node, StringNode):
            self.instructions.append(("PUSH_STR", node.value))
        elif isinstance(node, CharNode):
            self.instructions.append(("PUSH_STR", node.value))
        elif isinstance(node, BooleanNode):
            self.instructions.append(("PUSH_BOOL", node.value))
        elif isinstance(node, IdentifierNode):
            self.instructions.append(("LOAD_VAR", node.name))
        elif isinstance(node, BinaryOperationNode):
            self._emit_expr(node.left)
            self._emit_expr(node.right)
            self.instructions.append(("BINARY_OP", node.operator))
        elif isinstance(node, UnaryOperationNode):
            self._emit_expr(node.operand)
            self.instructions.append(("UNARY_OP", node.operator))
        elif isinstance(node, FunctionCallNode):
            for arg in node.arguments:
                self._emit_expr(arg)
            self.instructions.append(("CALL_FUNC", node.name, len(node.arguments), []))

    # ----------------------------------------------------------
    # IF
    # ----------------------------------------------------------

    def _emit_if(self, node: IfNode):
        end_label = self._new_label("IF_END")
        self._emit_expr(node.condition)
        if node.else_branch:
            else_label = self._new_label("ELSE")
            self.instructions.append(("JUMP_IF_FALSE", else_label))
            for stmt in node.then_branch:
                self._emit(stmt)
            self.instructions.append(("JUMP", end_label))
            self.instructions.append(("LABEL", else_label))
            for stmt in node.else_branch:
                self._emit(stmt)
        else:
            self.instructions.append(("JUMP_IF_FALSE", end_label))
            for stmt in node.then_branch:
                self._emit(stmt)
        self.instructions.append(("LABEL", end_label))

    # ----------------------------------------------------------
    # SWITCH
    # ----------------------------------------------------------

    def _emit_switch(self, node: SwitchNode):
        end_label = self._new_label("SWITCH_END")

        for case in node.cases:
            next_label = self._new_label("CASE_NEXT")

            if case.range_end:
                # Rango: var >= val_inicio && var <= val_fin
                self._emit_expr(node.expression)
                self._emit_expr(case.value)
                self.instructions.append(("BINARY_OP", ">="))
                self._emit_expr(node.expression)
                self._emit_expr(case.range_end)
                self.instructions.append(("BINARY_OP", "<="))
                self.instructions.append(("BINARY_OP", "&"))
            else:
                # Valor exacto
                self._emit_expr(node.expression)
                self._emit_expr(case.value)
                self.instructions.append(("BINARY_OP", "=="))

            self.instructions.append(("JUMP_IF_FALSE", next_label))
            for stmt in case.body:
                self._emit(stmt)
            self.instructions.append(("JUMP", end_label))
            self.instructions.append(("LABEL", next_label))

        if node.default_body:
            for stmt in node.default_body:
                self._emit(stmt)

        self.instructions.append(("LABEL", end_label))

    # ----------------------------------------------------------
    # FOR
    # ----------------------------------------------------------

    def _emit_for(self, node: ForNode):
        start_label = self._new_label("FOR_START")
        end_label   = self._new_label("FOR_END")

        if node.initializer:
            self._emit(node.initializer)

        self.instructions.append(("LOOP_BEGIN", end_label))
        self.instructions.append(("LABEL", start_label))

        if node.condition:
            self._emit_expr(node.condition)
            self.instructions.append(("JUMP_IF_FALSE", end_label))

        for stmt in node.body:
            self._emit(stmt)

        self.instructions.append(("JUMP", start_label))
        self.instructions.append(("LABEL", end_label))
        self.instructions.append(("LOOP_END",))

    # ----------------------------------------------------------
    # FUNCIONES
    # ----------------------------------------------------------

    def _emit_func(self, node: FunctionDeclarationNode):

        end_label = self._new_label("FUNC_END")

        self.instructions.append((
            "FUNC_DEF",
            node.name,
            end_label,
            node.parameters
        ))

        for stmt in node.body:
            self._emit(stmt)

        # retorno implícito
        self.instructions.append(("PUSH_NULL",))
        self.instructions.append(("RETURN",))

        self.instructions.append(("LABEL", end_label))
