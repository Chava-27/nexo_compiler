# lexer/lexer.py

import re
from typing import List

from lexer.token import Token
from lexer.token_type import TokenType
from lexer.keywords import KEYWORDS
import lexer.patterns as patterns


class Lexer:
    """
    Analizador léxico del lenguaje NEXO.
    Convierte el código fuente en una lista de tokens.
    Incluye manejo de indentación (INDENT/DEDENT) al estilo Python.
    """

    def __init__(self, source: str):
        self.source = source
        self.tokens: List[Token] = []
        self.line = 1
        self._indent_stack = [0]  # pila de niveles de indentación

    def tokenize(self) -> List[Token]:
        lines = self.source.splitlines()

        # Manejar comentarios multilínea que cruzan líneas
        full_source = self._strip_multiline_comments(self.source)
        lines = full_source.splitlines()

        for line_number, line in enumerate(lines, start=1):
            self.line = line_number

            # Línea vacía o solo espacios: ignorar
            stripped = line.rstrip()
            if not stripped or stripped.lstrip().startswith('//'):
                continue

            # Calcular indentación
            indent = len(line) - len(line.lstrip(' \t'))

            top = self._indent_stack[-1]

            if indent > top:
                self._indent_stack.append(indent)
                self.tokens.append(Token(TokenType.INDENT, 'INDENT', None, line_number, 1))

            while indent < self._indent_stack[-1]:
                self._indent_stack.pop()
                self.tokens.append(Token(TokenType.DEDENT, 'DEDENT', None, line_number, 1))

            # Tokenizar el contenido de la línea
            self._tokenize_line(stripped.lstrip(), line_number)

            self.tokens.append(
                Token(TokenType.NEWLINE, '\\n', None, line_number, len(stripped) + 1)
            )

        # Cerrar indentaciones pendientes
        while len(self._indent_stack) > 1:
            self._indent_stack.pop()
            self.tokens.append(Token(TokenType.DEDENT, 'DEDENT', None, self.line, 1))

        self.tokens.append(Token(TokenType.EOF, 'EOF', None, self.line + 1, 1))
        return self.tokens

    def _strip_multiline_comments(self, source: str) -> str:
        return re.sub(r'/\*[\s\S]*?\*/', '', source)

    def _tokenize_line(self, line: str, line_number: int):
        pos = 0
        length = len(line)

        while pos < length:
            char = line[pos]

            if char in ' \t':
                pos += 1
                continue

            if line[pos:].startswith('//'):
                break

            if char == '"':
                match = re.match(patterns.STRING, line[pos:])
                if match:
                    lexeme = match.group(0)
                    self.tokens.append(Token(TokenType.STRING, lexeme, lexeme[1:-1], line_number, pos + 1))
                    pos += len(lexeme)
                    continue
                raise SyntaxError(f"Cadena sin cerrar en línea {line_number}, columna {pos + 1}")

            if char == "'":
                match = re.match(patterns.CHAR, line[pos:])
                if match:
                    lexeme = match.group(0)
                    self.tokens.append(Token(TokenType.CHAR, lexeme, lexeme[1:-1], line_number, pos + 1))
                    pos += len(lexeme)
                    continue
                raise SyntaxError(f"Literal char inválido en línea {line_number}, columna {pos + 1}")

            two_chars = line[pos:pos + 2]
            if two_chars in patterns.DOUBLE_OPERATORS:
                token_name = patterns.DOUBLE_OPERATORS[two_chars]
                token_type = getattr(TokenType, token_name)
                self.tokens.append(Token(token_type, two_chars, None, line_number, pos + 1))
                pos += 2
                continue

            match = re.match(patterns.FLOAT, line[pos:])
            if match:
                lexeme = match.group(0)
                self.tokens.append(Token(TokenType.FLOAT, lexeme, float(lexeme), line_number, pos + 1))
                pos += len(lexeme)
                continue

            match = re.match(patterns.INTEGER, line[pos:])
            if match:
                lexeme = match.group(0)
                self.tokens.append(Token(TokenType.INTEGER, lexeme, int(lexeme), line_number, pos + 1))
                pos += len(lexeme)
                continue

            match = re.match(patterns.IDENTIFIER, line[pos:])
            if match:
                lexeme = match.group(0)
                token_type = KEYWORDS.get(lexeme, TokenType.IDENTIFIER)
                value = None
                if token_type == TokenType.TRUE:
                    value = True
                elif token_type == TokenType.FALSE:
                    value = False
                self.tokens.append(Token(token_type, lexeme, value, line_number, pos + 1))
                pos += len(lexeme)
                continue

            if char in patterns.SINGLE_OPERATORS:
                token_name = patterns.SINGLE_OPERATORS[char]
                token_type = getattr(TokenType, token_name)
                self.tokens.append(Token(token_type, char, None, line_number, pos + 1))
                pos += 1
                continue

            if char in patterns.DELIMITERS:
                token_name = patterns.DELIMITERS[char]
                token_type = getattr(TokenType, token_name)
                self.tokens.append(Token(token_type, char, None, line_number, pos + 1))
                pos += 1
                continue

            raise SyntaxError(f"Carácter no reconocido '{char}' en línea {line_number}, columna {pos + 1}")
