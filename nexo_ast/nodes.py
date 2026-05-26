# ast/nodes.py

from dataclasses import dataclass, field
from typing import List, Optional, Any


# ==========================================================
# NODOS BASE
# ==========================================================

@dataclass
class ASTNode:
    pass


@dataclass
class StatementNode(ASTNode):
    pass


@dataclass
class ExpressionNode(ASTNode):
    pass


# ==========================================================
# PROGRAMA
# ==========================================================

@dataclass
class ProgramNode(ASTNode):
    statements: List[StatementNode] = field(default_factory=list)


# ==========================================================
# LITERALES
# ==========================================================

@dataclass
class IntegerNode(ExpressionNode):
    value: int


@dataclass
class FloatNode(ExpressionNode):
    value: float


@dataclass
class StringNode(ExpressionNode):
    value: str


@dataclass
class CharNode(ExpressionNode):
    value: str


@dataclass
class BooleanNode(ExpressionNode):
    value: bool


# ==========================================================
# IDENTIFICADORES
# ==========================================================

@dataclass
class IdentifierNode(ExpressionNode):
    name: str


# ==========================================================
# EXPRESIONES
# ==========================================================

@dataclass
class BinaryOperationNode(ExpressionNode):
    left: ExpressionNode
    operator: Any
    right: ExpressionNode


@dataclass
class UnaryOperationNode(ExpressionNode):
    operator: Any
    operand: ExpressionNode


# ==========================================================
# DECLARACIONES Y ASIGNACIONES
# ==========================================================

@dataclass
class VariableItemNode(ASTNode):
    name: str
    value: Optional[ExpressionNode] = None


@dataclass
class VariableDeclarationNode(StatementNode):
    variables: List[VariableItemNode] = field(default_factory=list)


@dataclass
class ConstantDeclarationNode(StatementNode):
    constants: List[VariableItemNode] = field(default_factory=list)


@dataclass
class AssignmentNode(StatementNode):
    target: IdentifierNode
    value: ExpressionNode


@dataclass
class CompoundAssignmentNode(StatementNode):
    target: IdentifierNode
    operator: Any
    value: ExpressionNode


@dataclass
class IncrementNode(StatementNode):
    target: IdentifierNode


@dataclass
class DecrementNode(StatementNode):
    target: IdentifierNode


# ==========================================================
# IMPRESIÓN
# ==========================================================

@dataclass
class PrintNode(StatementNode):
    expression: ExpressionNode


@dataclass
class PrintFNode(StatementNode):
    arguments: List[ExpressionNode] = field(default_factory=list)


# ==========================================================
# CONTROL DE FLUJO
# ==========================================================

@dataclass
class IfNode(StatementNode):
    condition: ExpressionNode
    then_branch: List[StatementNode] = field(default_factory=list)
    else_branch: Optional[List[StatementNode]] = None


@dataclass
class CaseNode(ASTNode):
    value: Optional[ExpressionNode]
    range_end: Optional[ExpressionNode]
    body: List[StatementNode] = field(default_factory=list)


@dataclass
class SwitchNode(StatementNode):
    expression: ExpressionNode
    cases: List[CaseNode] = field(default_factory=list)
    default_body: Optional[List[StatementNode]] = None


@dataclass
class ForNode(StatementNode):
    initializer: Optional[StatementNode]
    condition: Optional[ExpressionNode]
    body: List[StatementNode] = field(default_factory=list)


@dataclass
class BreakNode(StatementNode):
    pass


@dataclass
class ContinueNode(StatementNode):
    pass


# ==========================================================
# FUNCIONES
# ==========================================================

@dataclass
class FunctionDeclarationNode(StatementNode):
    name: str
    parameters: List[str] = field(default_factory=list)
    body: List[StatementNode] = field(default_factory=list)


@dataclass
class ReturnNode(StatementNode):
    value: Optional[ExpressionNode] = None


@dataclass
class FunctionCallNode(ExpressionNode):
    name: str
    arguments: List[ExpressionNode] = field(default_factory=list)


# ==========================================================
# MANEJO DE ERRORES
# ==========================================================

@dataclass
class TryCatchNode(StatementNode):
    try_body: List[StatementNode] = field(default_factory=list)
    error_name: str = "err"
    catch_body: List[StatementNode] = field(default_factory=list)