# lexer/keywords.py

from lexer.token_type import TokenType


KEYWORDS = {
    # ==========================================================
    # DECLARACIÓN DE VARIABLES Y CONSTANTES
    # ==========================================================
    "var": TokenType.VAR,
    "const": TokenType.CONST,

    # ==========================================================
    # ENTRADA / SALIDA
    # ==========================================================
    "print": TokenType.PRINT,
    "print_f": TokenType.PRINT_F,

    # ==========================================================
    # ESTRUCTURAS DE CONTROL
    # ==========================================================
    "if": TokenType.IF,
    "else": TokenType.ELSE,
    "swich": TokenType.SWICH,
    "default": TokenType.DEFAULT,
    "range": TokenType.RANGE,
    "for": TokenType.FOR,

    # ==========================================================
    # FUNCIONES
    # ==========================================================
    "func": TokenType.FUNC,
    "return": TokenType.RETURN,

    # ==========================================================
    # MANEJO DE ERRORES
    # ==========================================================
    "try": TokenType.TRY,
    "catch": TokenType.CATCH,

    # ==========================================================
    # CONTROL DE FLUJO
    # ==========================================================
    "break": TokenType.BREAK,
    "continue": TokenType.CONTINUE,

    # ==========================================================
    # LITERALES BOOLEANOS
    # ==========================================================
    "true": TokenType.TRUE,
    "false": TokenType.FALSE,
}