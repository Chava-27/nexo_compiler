# parser/parser.py

from typing import List, Optional

from lexer.token import Token
from lexer.token_type import TokenType
from parser.parser_error import ParserError
from nexo_ast.nodes import *


class Parser:
    """
    Analizador sintáctico del lenguaje NEXO.
    Convierte la lista de tokens en un AST (Abstract Syntax Tree).
    """

    def __init__(self, tokens: List[Token]):
        self.tokens = [t for t in tokens if t.type not in (TokenType.NEWLINE,)]
        self.current = 0

    # ----------------------------------------------------------
    # UTILIDADES
    # ----------------------------------------------------------

    def _peek(self) -> Token:
        return self.tokens[self.current]

    def _peek_next(self) -> Optional[Token]:
        if self.current + 1 < len(self.tokens):
            return self.tokens[self.current + 1]
        return None

    def _is_at_end(self) -> bool:
        return self._peek().type == TokenType.EOF

    def _advance(self) -> Token:
        token = self.tokens[self.current]
        self.current += 1
        return token

    def _check(self, *types: TokenType) -> bool:
        return self._peek().type in types

    def _match(self, *types: TokenType) -> bool:
        if self._check(*types):
            self._advance()
            return True
        return False

    def _expect(self, token_type: TokenType, msg: str = "") -> Token:
        if self._check(token_type):
            return self._advance()
        tok = self._peek()
        raise ParserError(
            msg or f"Se esperaba {token_type.name} pero se encontró "
                   f"'{tok.lexeme}' en línea {tok.line}, columna {tok.column}"
        )

    # ----------------------------------------------------------
    # ENTRY POINT
    # ----------------------------------------------------------

    def parse(self) -> ProgramNode:
        statements = []
        while not self._is_at_end():
            stmt = self._parse_statement()
            if stmt:
                statements.append(stmt)
        return ProgramNode(statements=statements)

    # ----------------------------------------------------------
    # STATEMENTS
    # ----------------------------------------------------------

    def _parse_statement(self) -> Optional[StatementNode]:
        tok = self._peek()

        if tok.type == TokenType.VAR:
            return self._parse_var_declaration()
        if tok.type == TokenType.CONST:
            return self._parse_const_declaration()
        if tok.type == TokenType.PRINT:
            return self._parse_print()
        if tok.type == TokenType.PRINT_F:
            return self._parse_printf()
        if tok.type == TokenType.IF:
            return self._parse_if()
        if tok.type == TokenType.SWICH:
            return self._parse_swich()
        if tok.type == TokenType.FOR:
            return self._parse_for()
        if tok.type == TokenType.FUNC:
            return self._parse_function()
        if tok.type == TokenType.RETURN:
            return self._parse_return()
        if tok.type == TokenType.TRY:
            return self._parse_try_catch()
        if tok.type == TokenType.BREAK:
            self._advance()
            return BreakNode()
        if tok.type == TokenType.CONTINUE:
            self._advance()
            return ContinueNode()
        if tok.type == TokenType.IDENTIFIER:
            return self._parse_identifier_statement()

        raise ParserError(
            f"Token inesperado '{tok.lexeme}' en línea {tok.line}, columna {tok.column}"
        )

    # ----------------------------------------------------------
    # VAR / CONST
    # ----------------------------------------------------------

    def _parse_var_declaration(self) -> VariableDeclarationNode:
        self._expect(TokenType.VAR)
        variables = []
        while True:
            name_tok = self._expect(TokenType.IDENTIFIER, "Se esperaba nombre de variable")
            value = None
            if self._match(TokenType.ASSIGN):
                value = self._parse_expression()
            variables.append(VariableItemNode(name=name_tok.lexeme, value=value))
            if not self._match(TokenType.COMMA):
                break
        return VariableDeclarationNode(variables=variables)

    def _parse_const_declaration(self) -> ConstantDeclarationNode:
        self._expect(TokenType.CONST)
        constants = []
        while True:
            name_tok = self._expect(TokenType.IDENTIFIER, "Se esperaba nombre de constante")
            self._expect(TokenType.ASSIGN, "Las constantes deben inicializarse con '='")
            value = self._parse_expression()
            constants.append(VariableItemNode(name=name_tok.lexeme, value=value))
            if not self._match(TokenType.COMMA):
                break
        return ConstantDeclarationNode(constants=constants)

    # ----------------------------------------------------------
    # PRINT / PRINT_F
    # ----------------------------------------------------------

    def _parse_print(self) -> PrintNode:
        self._expect(TokenType.PRINT)
        self._expect(TokenType.LPAREN)
        expr = self._parse_expression()
        self._expect(TokenType.RPAREN)
        return PrintNode(expression=expr)

    def _parse_printf(self) -> PrintFNode:
        self._expect(TokenType.PRINT_F)
        self._expect(TokenType.LPAREN)
        args = []
        if not self._check(TokenType.RPAREN):
            args.append(self._parse_expression())
            while self._match(TokenType.COMMA):
                args.append(self._parse_expression())
        self._expect(TokenType.RPAREN)
        return PrintFNode(arguments=args)

    # ----------------------------------------------------------
    # IF / ELSE  (con operador ternario)
    # ----------------------------------------------------------

    def _parse_if(self) -> IfNode:
        self._expect(TokenType.IF)
        self._expect(TokenType.LPAREN)
        condition = self._parse_expression()
        self._expect(TokenType.RPAREN)

        # Consumir ':' si existe (es opcional en la sintaxis ternaria)
        self._match(TokenType.COLON)

        # Ternario en línea: if(cond) stmt | stmt   o   if(cond): stmt | stmt
        if not self._check(TokenType.INDENT):
            then_stmt = self._parse_statement()
            else_branch = None
            if self._match(TokenType.PIPE):
                else_branch = [self._parse_statement()]
            return IfNode(condition=condition, then_branch=[then_stmt], else_branch=else_branch)

        # Bloque indentado
        then_branch = self._parse_block()
        else_branch = None
        if self._check(TokenType.ELSE):
            self._advance()
            self._expect(TokenType.COLON)
            else_branch = self._parse_block()

        return IfNode(condition=condition, then_branch=then_branch, else_branch=else_branch)

    # ----------------------------------------------------------
    # SWICH
    # ----------------------------------------------------------

    def _parse_swich(self) -> SwitchNode:
        self._expect(TokenType.SWICH)
        self._expect(TokenType.LPAREN)
        expr = self._parse_expression()
        self._expect(TokenType.RPAREN)
        self._expect(TokenType.COLON)
        self._expect(TokenType.INDENT)

        cases = []
        default_body = None

        while not self._check(TokenType.DEDENT) and not self._is_at_end():
            if self._check(TokenType.DEFAULT):
                self._advance()
                self._expect(TokenType.COLON)
                default_body = self._parse_block()
            else:
                # valor exacto: IDENTIFIER valor:   o   IDENTIFIER val range val:
                self._expect(TokenType.IDENTIFIER)  # consume el nombre de la variable
                case_val = self._parse_expression()
                range_end = None
                if self._match(TokenType.RANGE):
                    range_end = self._parse_expression()
                self._expect(TokenType.COLON)
                body = self._parse_block()
                cases.append(CaseNode(value=case_val, range_end=range_end, body=body))

        self._match(TokenType.DEDENT)
        return SwitchNode(expression=expr, cases=cases, default_body=default_body)

    # ----------------------------------------------------------
    # FOR
    # ----------------------------------------------------------

    def _parse_for(self) -> ForNode:
        self._expect(TokenType.FOR)
        self._expect(TokenType.LPAREN)

        initializer = None
        condition = None

        if self._check(TokenType.RPAREN):
            self._advance()
        elif self._check(TokenType.VAR):
            self._advance()  # consume VAR
            name_tok = self._expect(TokenType.IDENTIFIER)
            self._expect(TokenType.ASSIGN)
            val = self._parse_expression()
            initializer = VariableDeclarationNode(
                variables=[VariableItemNode(name=name_tok.lexeme, value=val)]
            )
            if self._match(TokenType.COMMA):
                condition = self._parse_expression()
            self._expect(TokenType.RPAREN)
        else:
            condition = self._parse_expression()
            self._expect(TokenType.RPAREN)

        self._expect(TokenType.COLON)
        body = self._parse_block()
        return ForNode(initializer=initializer, condition=condition, body=body)

    # ----------------------------------------------------------
    # FUNCIONES
    # ----------------------------------------------------------

    def _parse_function(self) -> FunctionDeclarationNode:
        self._expect(TokenType.FUNC)
        name_tok = self._expect(TokenType.IDENTIFIER, "Se esperaba nombre de función")
        self._expect(TokenType.LPAREN)
        params = []
        if not self._check(TokenType.RPAREN):
            params.append(self._expect(TokenType.IDENTIFIER).lexeme)
            while self._match(TokenType.COMMA):
                params.append(self._expect(TokenType.IDENTIFIER).lexeme)
        self._expect(TokenType.RPAREN)
        self._expect(TokenType.COLON)
        body = self._parse_block()
        return FunctionDeclarationNode(name=name_tok.lexeme, parameters=params, body=body)

    def _parse_return(self) -> ReturnNode:
        self._expect(TokenType.RETURN)
        value = None

        if not self._is_at_end() and not self._check(TokenType.DEDENT, TokenType.EOF, TokenType.NEWLINE):
            try:
                value = self._parse_expression()
            except Exception:
                pass

        return ReturnNode(value=value)

    # ----------------------------------------------------------
    # TRY / CATCH
    # ----------------------------------------------------------

    def _parse_try_catch(self) -> TryCatchNode:
        self._expect(TokenType.TRY)
        self._expect(TokenType.COLON)
        try_body = self._parse_block()
        self._expect(TokenType.CATCH, "Se esperaba 'catch' después del bloque try")
        self._expect(TokenType.LPAREN)
        err_tok = self._expect(TokenType.IDENTIFIER, "Se esperaba nombre del error")
        self._expect(TokenType.RPAREN)
        self._expect(TokenType.COLON)
        catch_body = self._parse_block()
        return TryCatchNode(try_body=try_body, error_name=err_tok.lexeme, catch_body=catch_body)

    # ----------------------------------------------------------
    # BLOQUE (INDENT / DEDENT)
    # ----------------------------------------------------------

    BLOCK_END_TOKENS = {TokenType.ELSE, TokenType.EOF, TokenType.CATCH, TokenType.DEDENT}

    def _parse_block(self) -> List[StatementNode]:
        statements = []
        if self._match(TokenType.INDENT):
            while not self._check(TokenType.DEDENT) and not self._is_at_end():
                if self._peek().type in self.BLOCK_END_TOKENS:
                    break
                stmt = self._parse_statement()
                if stmt:
                    statements.append(stmt)
            self._match(TokenType.DEDENT)
        else:
            if self._peek().type not in self.BLOCK_END_TOKENS:
                stmt = self._parse_statement()
                if stmt:
                    statements.append(stmt)
        return statements

    # ----------------------------------------------------------
    # STATEMENTS CON IDENTIFICADOR
    # ----------------------------------------------------------

    def _parse_identifier_statement(self) -> StatementNode:
        name_tok = self._advance()

        if self._match(TokenType.INCREMENT):
            return IncrementNode(target=IdentifierNode(name=name_tok.lexeme))

        if self._match(TokenType.DECREMENT):
            return DecrementNode(target=IdentifierNode(name=name_tok.lexeme))

        if self._check(TokenType.PLUS_ASSIGN, TokenType.MINUS_ASSIGN,
                       TokenType.MULTIPLY_ASSIGN, TokenType.DIVIDE_ASSIGN):
            op_tok = self._advance()
            value = self._parse_expression()
            return CompoundAssignmentNode(
                target=IdentifierNode(name=name_tok.lexeme),
                operator=op_tok.lexeme[0],
                value=value,
            )

        if self._match(TokenType.ASSIGN):
            value = self._parse_expression()
            return AssignmentNode(
                target=IdentifierNode(name=name_tok.lexeme),
                value=value,
            )

        # Bug 3 fix: llamada a función como statement
        if self._match(TokenType.LPAREN):
            args = []
            if not self._check(TokenType.RPAREN):
                args.append(self._parse_expression())
                while self._match(TokenType.COMMA):
                    args.append(self._parse_expression())
            self._expect(TokenType.RPAREN)
            return FunctionCallNode(name=name_tok.lexeme, arguments=args)

        raise ParserError(
            f"Sentencia inválida con '{name_tok.lexeme}' "
            f"en línea {name_tok.line}, columna {name_tok.column}"
        )

    # ----------------------------------------------------------
    # EXPRESIONES
    # ----------------------------------------------------------

    def _parse_expression(self) -> ExpressionNode:
        return self._parse_or()

    def _parse_or(self) -> ExpressionNode:
        left = self._parse_and()
        while self._check(TokenType.PIPE):
            op = self._advance()
            right = self._parse_and()
            left = BinaryOperationNode(left=left, operator=op.lexeme, right=right)
        return left

    def _parse_and(self) -> ExpressionNode:
        return self._parse_comparison()

    def _parse_comparison(self) -> ExpressionNode:
        left = self._parse_addition()
        while self._check(TokenType.EQUAL, TokenType.NOT_EQUAL,
                          TokenType.LESS_THAN, TokenType.GREATER_THAN,
                          TokenType.LESS_EQUAL, TokenType.GREATER_EQUAL):
            op = self._advance()
            right = self._parse_addition()
            left = BinaryOperationNode(left=left, operator=op.lexeme, right=right)
        return left

    def _parse_addition(self) -> ExpressionNode:
        left = self._parse_multiplication()
        while self._check(TokenType.PLUS, TokenType.MINUS):
            op = self._advance()
            right = self._parse_multiplication()
            left = BinaryOperationNode(left=left, operator=op.lexeme, right=right)
        return left

    def _parse_multiplication(self) -> ExpressionNode:
        left = self._parse_unary()
        while self._check(TokenType.MULTIPLY, TokenType.DIVIDE, TokenType.MODULO):
            op = self._advance()
            right = self._parse_unary()
            left = BinaryOperationNode(left=left, operator=op.lexeme, right=right)
        return left

    def _parse_unary(self) -> ExpressionNode:
        if self._check(TokenType.NOT):
            op = self._advance()
            return UnaryOperationNode(operator=op.lexeme, operand=self._parse_unary())
        if self._check(TokenType.MINUS):
            op = self._advance()
            return UnaryOperationNode(operator=op.lexeme, operand=self._parse_unary())
        return self._parse_primary()

    def _parse_primary(self) -> ExpressionNode:
        tok = self._peek()

        if tok.type == TokenType.INTEGER:
            self._advance()
            return IntegerNode(value=tok.value)
        if tok.type == TokenType.FLOAT:
            self._advance()
            return FloatNode(value=tok.value)
        if tok.type == TokenType.STRING:
            self._advance()
            return StringNode(value=tok.value)
        if tok.type == TokenType.CHAR:
            self._advance()
            return CharNode(value=tok.value)
        if tok.type == TokenType.TRUE:
            self._advance()
            return BooleanNode(value=True)
        if tok.type == TokenType.FALSE:
            self._advance()
            return BooleanNode(value=False)
        if tok.type == TokenType.IDENTIFIER:
            self._advance()
            if self._check(TokenType.LPAREN):
                self._advance()
                args = []
                if not self._check(TokenType.RPAREN):
                    args.append(self._parse_expression())
                    while self._match(TokenType.COMMA):
                        args.append(self._parse_expression())
                self._expect(TokenType.RPAREN)
                return FunctionCallNode(name=tok.lexeme, arguments=args)
            return IdentifierNode(name=tok.lexeme)
        if tok.type == TokenType.LPAREN:
            self._advance()
            expr = self._parse_expression()
            self._expect(TokenType.RPAREN)
            return expr

        raise ParserError(
            f"Expresión inválida: token inesperado '{tok.lexeme}' "
            f"en línea {tok.line}, columna {tok.column}"
        )
