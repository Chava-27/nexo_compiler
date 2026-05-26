# lexer/token_type.py

from enum import Enum, auto


class TokenType(Enum):
    # ==========================================================
    # PALABRAS RESERVADAS
    # ==========================================================
    VAR = auto()
    CONST = auto()
    PRINT = auto()
    PRINT_F = auto()
    IF = auto()
    ELSE = auto()
    SWICH = auto()
    DEFAULT = auto()
    RANGE = auto()
    FOR = auto()
    FUNC = auto()
    RETURN = auto()
    TRY = auto()
    CATCH = auto()
    BREAK = auto()
    CONTINUE = auto()
    TRUE = auto()
    FALSE = auto()

    # ==========================================================
    # IDENTIFICADORES Y LITERALES
    # ==========================================================
    IDENTIFIER = auto()
    INTEGER = auto()
    FLOAT = auto()
    STRING = auto()
    CHAR = auto()

    # ==========================================================
    # OPERADORES ARITMÉTICOS
    # ==========================================================
    PLUS = auto()              # +
    MINUS = auto()             # -
    MULTIPLY = auto()          # *
    DIVIDE = auto()            # /
    MODULO = auto()            # %

    # ==========================================================
    # OPERADORES DE ASIGNACIÓN COMPUESTA
    # ==========================================================
    PLUS_ASSIGN = auto()       # +=
    MINUS_ASSIGN = auto()      # -=
    MULTIPLY_ASSIGN = auto()   # *=
    DIVIDE_ASSIGN = auto()     # /=

    # ==========================================================
    # OPERADORES DE INCREMENTO / DECREMENTO
    # ==========================================================
    INCREMENT = auto()         # ++
    DECREMENT = auto()         # --

    # ==========================================================
    # OPERADORES RELACIONALES Y LÓGICOS
    # ==========================================================
    ASSIGN = auto()            # =
    EQUAL = auto()             # ==
    NOT_EQUAL = auto()         # !=
    LESS_THAN = auto()         # <
    GREATER_THAN = auto()      # >
    LESS_EQUAL = auto()        # <=
    GREATER_EQUAL = auto()     # >=
    NOT = auto()               # !

    # ==========================================================
    # OPERADORES ESPECIALES
    # ==========================================================
    PIPE = auto()              # |
    # En NEXO:
    #   condicion ? verdadero : falso
    # se simplifica a:
    #   verdadero | falso

    # ==========================================================
    # DELIMITADORES
    # ==========================================================
    LPAREN = auto()            # (
    RPAREN = auto()            # )
    LBRACE = auto()            # {
    RBRACE = auto()            # }
    LBRACKET = auto()          # [
    RBRACKET = auto()          # ]
    COMMA = auto()             # ,
    COLON = auto()             # :

    # ==========================================================
    # TOKENS ESPECIALES
    # ==========================================================
    NEWLINE = auto()           # Fin de línea
    INDENT = auto()            # Aumento de indentación
    DEDENT = auto()            # Disminución de indentación
    EOF = auto()               # Fin de archivo