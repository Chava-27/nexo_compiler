# lexer/token.py

from dataclasses import dataclass
from typing import Any

from lexer.token_type import TokenType


@dataclass
class Token:
    """
    Representa un token generado por el analizador léxico.
    """

    type: TokenType
    lexeme: str
    value: Any
    line: int
    column: int

    def __repr__(self) -> str:
        """
        Representación legible del token para depuración.
        """

        if self.value is not None:
            return (
                f"Token("
                f"type={self.type.name}, "
                f"lexeme={self.lexeme!r}, "
                f"value={self.value!r}, "
                f"line={self.line}, "
                f"column={self.column}"
                f")"
            )

        return (
            f"Token("
            f"type={self.type.name}, "
            f"lexeme={self.lexeme!r}, "
            f"line={self.line}, "
            f"column={self.column}"
            f")"
        )