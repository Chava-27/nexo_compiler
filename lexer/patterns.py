# lexer/patterns.py
"""
Expresiones regulares y tablas auxiliares del analizador léxico de NEXO.
NOTA: Los patrones de FLOAT e INTEGER NO incluyen signo negativo.
      Los negativos se manejan como operador unario en el parser.
"""

COMMENT_SINGLE = r"//.*"
COMMENT_MULTI  = r"/\*[\s\S]*?\*/"

# Literales (sin signo: el '-' es operador unario)
FLOAT      = r"\d+\.\d+"
INTEGER    = r"\d+"
STRING     = r'"([^"\\]|\\.)*"'
CHAR       = r"'([^'\\]|\\.)'"
IDENTIFIER = r"[a-zA-Z_][a-zA-Z0-9_]*"

# Operadores de dos caracteres (evaluados antes que los de uno)
DOUBLE_OPERATORS = {
    "+=": "PLUS_ASSIGN",
    "-=": "MINUS_ASSIGN",
    "*=": "MULTIPLY_ASSIGN",
    "/=": "DIVIDE_ASSIGN",
    "++": "INCREMENT",
    "--": "DECREMENT",
    "==": "EQUAL",
    "!=": "NOT_EQUAL",
    "<=": "LESS_EQUAL",
    ">=": "GREATER_EQUAL",
}

SINGLE_OPERATORS = {
    "+": "PLUS",
    "-": "MINUS",
    "*": "MULTIPLY",
    "/": "DIVIDE",
    "%": "MODULO",
    "=": "ASSIGN",
    "<": "LESS_THAN",
    ">": "GREATER_THAN",
    "!": "NOT",
    "|": "PIPE",
}

DELIMITERS = {
    "(": "LPAREN",
    ")": "RPAREN",
    "{": "LBRACE",
    "}": "RBRACE",
    "[": "LBRACKET",
    "]": "RBRACKET",
    ",": "COMMA",
    ":": "COLON",
}

WHITESPACE = r"[ \t]+"
