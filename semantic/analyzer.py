# semantic/analyzer.py

from typing import List, Optional

from nexo_ast.nodes import *
from semantic.symbol_table import SymbolTable, Symbol
from semantic.semantic_error import SemanticError


class SemanticAnalyzer:
    """
    Analizador semántico del lenguaje NEXO.

    Reglas:
    - Verifica declaraciones
    - Controla scopes
    - Valida constantes
    - Valida break/continue
    """

    def __init__(self):
        self.symbol_table = SymbolTable()
        self.loop_depth = 0  # controla break/continue

    # ==========================================================
    # ENTRY POINT
    # ==========================================================

    def analyze(self, node: ProgramNode):
        for stmt in node.statements:
            self._analyze_statement(stmt)

    # ==========================================================
    # STATEMENTS
    # ==========================================================

    def _analyze_statement(self, node: StatementNode):
        if isinstance(node, VariableDeclarationNode):
            self._var_declaration(node)

        elif isinstance(node, ConstantDeclarationNode):
            self._const_declaration(node)

        elif isinstance(node, AssignmentNode):
            self._assignment(node)

        elif isinstance(node, CompoundAssignmentNode):
            self._compound_assignment(node)

        elif isinstance(node, IncrementNode):
            self._increment(node)

        elif isinstance(node, DecrementNode):
            self._decrement(node)

        elif isinstance(node, PrintNode):
            self._expr(node.expression)

        elif isinstance(node, PrintFNode):
            for arg in node.arguments:
                self._expr(arg)

        elif isinstance(node, IfNode):
            self._if(node)

        elif isinstance(node, ForNode):
            self._for(node)

        elif isinstance(node, BreakNode):
            self._break(node)

        elif isinstance(node, ContinueNode):
            self._continue(node)

        elif isinstance(node, FunctionDeclarationNode):
            self._function(node)

        elif isinstance(node, ReturnNode):
            if node.value:
                self._expr(node.value)

        elif isinstance(node, TryCatchNode):
            self._try_catch(node)

    # ==========================================================
    # VARIABLES
    # ==========================================================

    def _var_declaration(self, node: VariableDeclarationNode):
        for var in node.variables:
            if self.symbol_table.lookup(var.name):
                raise SemanticError(f"Variable '{var.name}' ya declarada")

            value = None
            if var.value:
                value = self._expr(var.value)

            self.symbol_table.define(
                Symbol(var.name, "var", value, False)
            )

    def _const_declaration(self, node: ConstantDeclarationNode):
        for const in node.constants:
            if self.symbol_table.lookup(const.name):
                raise SemanticError(f"Constante '{const.name}' ya declarada")

            value = None
            if const.value:
                value = self._expr(const.value)

            self.symbol_table.define(
                Symbol(const.name, "const", value, True)
            )

    # ==========================================================
    # ASIGNACIÓN
    # ==========================================================

    def _assignment(self, node: AssignmentNode):
        symbol = self.symbol_table.lookup(node.target.name)

        if not symbol:
            raise SemanticError(f"Variable '{node.target.name}' no definida")

        if symbol.is_const:
            raise SemanticError(f"No se puede modificar la constante '{node.target.name}'")

        symbol.value = self._expr(node.value)

    def _compound_assignment(self, node: CompoundAssignmentNode):
        symbol = self.symbol_table.lookup(node.target.name)

        if not symbol:
            raise SemanticError(f"Variable '{node.target.name}' no definida")

        if symbol.is_const:
            raise SemanticError(f"No se puede modificar la constante '{node.target.name}'")

        self._expr(node.value)

    def _increment(self, node: IncrementNode):
        symbol = self.symbol_table.lookup(node.target.name)

        if not symbol:
            raise SemanticError(f"Variable '{node.target.name}' no definida")

    def _decrement(self, node: DecrementNode):
        symbol = self.symbol_table.lookup(node.target.name)

        if not symbol:
            raise SemanticError(f"Variable '{node.target.name}' no definida")

    # ==========================================================
    # EXPRESIONES (base mínima)
    # ==========================================================

    def _expr(self, node):
        if isinstance(node, (IntegerNode, FloatNode, StringNode, CharNode, BooleanNode)):
            return node.value

        if isinstance(node, IdentifierNode):
            symbol = self.symbol_table.lookup(node.name)
            if not symbol:
                raise SemanticError(f"Variable '{node.name}' no definida")
            return symbol.value

        if isinstance(node, BinaryOperationNode):
            left = self._expr(node.left)
            right = self._expr(node.right)
            return (left, node.operator, right)

        if isinstance(node, UnaryOperationNode):
            operand = self._expr(node.operand)
            return (node.operator, operand)

        if isinstance(node, FunctionCallNode):
            symbol = self.symbol_table.lookup(node.name)

            if not symbol:
                raise SemanticError(
                    f"Función '{node.name}' no definida"
                )

            if symbol.type != "function":
                raise SemanticError(
                    f"'{node.name}' no es una función"
                )

            for arg in node.arguments:
                self._expr(arg)

            return "function_call"

        return None

    # ==========================================================
    # IF
    # ==========================================================

    def _if(self, node: IfNode):
        self._expr(node.condition)

        self.symbol_table.enter_scope()
        for stmt in node.then_branch:
            self._analyze_statement(stmt)
        self.symbol_table.exit_scope()

        if node.else_branch:
            self.symbol_table.enter_scope()
            for stmt in node.else_branch:
                self._analyze_statement(stmt)
            self.symbol_table.exit_scope()

    # ==========================================================
    # FOR
    # ==========================================================

    def _for(self, node: ForNode):
        self.loop_depth += 1

        if node.initializer:
            self._analyze_statement(node.initializer)

        if node.condition:
            self._expr(node.condition)

        self.symbol_table.enter_scope()
        for stmt in node.body:
            self._analyze_statement(stmt)
        self.symbol_table.exit_scope()

        self.loop_depth -= 1

    # ==========================================================
    # BREAK / CONTINUE
    # ==========================================================

    def _break(self, node: BreakNode):
        if self.loop_depth == 0:
            raise SemanticError("'break' fuera de un ciclo")

    def _continue(self, node: ContinueNode):
        if self.loop_depth == 0:
            raise SemanticError("'continue' fuera de un ciclo")

    # ==========================================================
    # FUNCIONES (básico)
    # ==========================================================

    def _function(self, node: FunctionDeclarationNode):

        self.symbol_table.define(
            Symbol(node.name, "function", node, False)
        )

        self.symbol_table.enter_scope()

        for param in node.parameters:
            self.symbol_table.define(
                Symbol(param, "var", None, False)
            )

        for stmt in node.body:
            self._analyze_statement(stmt)

        self.symbol_table.exit_scope()

    # ==========================================================
    # TRY / CATCH
    # ==========================================================

    def _try_catch(self, node: TryCatchNode):
        self.symbol_table.enter_scope()

        for stmt in node.try_body:
            self._analyze_statement(stmt)

        self.symbol_table.exit_scope()

        self.symbol_table.enter_scope()

        for stmt in node.catch_body:
            self._analyze_statement(stmt)

        self.symbol_table.exit_scope()