"""
Recursive Descent Parser for MicroJava Compiler
Implements a top-down parser with one function per non-terminal.
Uses transformed (left-recursion-free) grammar.
Generates an Abstract Syntax Tree (AST).
"""

from typing import Optional, List, Any
from token_types import Token, TokenType
from lexer import Lexer
from ast_nodes import *
from symbol_table import SymbolTable, SymbolEntry, SymbolKind
from error_handler import ErrorHandler, Synchronizer


class RecursiveDescentParser:
    """
    Recursive Descent Parser for MicroJava.
    Parses the token stream and builds an AST.
    """

    def __init__(self, lexer: Lexer, error_handler: ErrorHandler = None,
                 symbol_table: SymbolTable = None):
        self.lexer = lexer
        self.error_handler = error_handler or ErrorHandler()
        self.symbol_table = symbol_table or SymbolTable()
        self.current_token: Token = None
        self.ast: Optional[ProgramNode] = None
        self.parsing_trace: List[str] = []

    def _trace(self, msg: str):
        """Add entry to parsing trace."""
        self.parsing_trace.append(msg)

    def _advance(self):
        """Get next token from lexer."""
        self.current_token = self.lexer.get_next_token()

    def _expect(self, token_type: TokenType) -> bool:
        """Check if current token matches expected type, consume if yes."""
        if self.current_token.type == token_type:
            token = self.current_token
            self._advance()
            return True, token
        return False, self.current_token

    def _match(self, token_type: TokenType) -> Optional[Token]:
        """Match and consume a token of given type, or report error."""
        if self.current_token.type == token_type:
            token = self.current_token
            self._advance()
            return token

        self.error_handler.syntax_error(
            f"Expected {token_type.name}, got {self.current_token.type.name}",
            self.current_token.line, self.current_token.column,
            expected=token_type.name, found=self.current_token.type.name
        )
        return None

    def _match_value(self, value: str) -> Optional[Token]:
        """Match and consume a token with given value."""
        if self.current_token.value == value:
            token = self.current_token
            self._advance()
            return token
        return None

    def _is_token(self, *token_types: TokenType) -> bool:
        """Check if current token is one of the given types."""
        return self.current_token.type in token_types

    def _is_value(self, *values: str) -> bool:
        """Check if current token value is one of the given values."""
        return self.current_token.value in values

    def _sync_to(self, sync_set):
        """Panic-mode recovery: skip tokens until synchronization point."""
        while self.current_token.type != TokenType.EOF:
            if self.current_token.type.name.lower() in sync_set or \
               self.current_token.value in sync_set:
                self.error_handler.clear_panic()
                return
            self._advance()

    def parse(self) -> Optional[ProgramNode]:
        """Parse the entire program and return AST."""
        self._advance()  # Get first token
        self._trace("Starting parse")

        try:
            self.ast = self._parse_program()
            if self.current_token.type != TokenType.EOF:
                self.error_handler.syntax_error(
                    f"Unexpected token after program end: {self.current_token.value}",
                    self.current_token.line, self.current_token.column
                )
            self._trace("Parse complete")
            return self.ast
        except Exception as e:
            self.error_handler.syntax_error(
                f"Fatal parse error: {str(e)}",
                self.current_token.line if self.current_token else 0,
                self.current_token.column if self.current_token else 0
            )
            return None

    # ---- Grammar Rules ----

    def _parse_program(self) -> Optional[ProgramNode]:
        """Program = 'program' ident DeclList '{' MethodDeclList '}'."""
        self._trace("Parsing Program")
        line = self.current_token.line

        self._match(TokenType.PROGRAM)

        name_token = self._match(TokenType.IDENT)
        name = name_token.value if name_token else "unknown"

        declarations = self._parse_decl_list()

        self._match(TokenType.LBRACE)

        self.symbol_table.open_scope("program")
        methods = self._parse_method_decl_list()
        self._match(TokenType.RBRACE)
        self.symbol_table.close_scope()

        return ProgramNode(name, declarations, methods, line, 1)

    def _parse_decl_list(self) -> List[ASTNode]:
        """DeclList = {ConstDecl | VarDecl | ClassDecl}."""
        self._trace("Parsing DeclList")
        decls = []

        while self._is_token(TokenType.FINAL, TokenType.IDENT, TokenType.CLASS):
            if self._is_token(TokenType.FINAL):
                decl = self._parse_const_decl()
                if decl:
                    decls.append(decl)
            elif self._is_token(TokenType.CLASS):
                decl = self._parse_class_decl()
                if decl:
                    decls.append(decl)
            elif self._is_token(TokenType.IDENT):
                # Could be VarDecl - check if it's a type
                decl = self._parse_var_decl()
                if decl:
                    decls.append(decl)
            else:
                break

        return decls

    def _parse_const_decl(self) -> Optional[ConstDeclNode]:
        """ConstDecl = 'final' Type ident '=' (number | charConst) ';'."""
        self._trace("Parsing ConstDecl")
        line = self.current_token.line
        col = self.current_token.column

        self._match(TokenType.FINAL)
        const_type = self._parse_type()
        name_token = self._match(TokenType.IDENT)
        name = name_token.value if name_token else "unknown"

        self._match(TokenType.ASSIGN)

        value = None
        if self._is_token(TokenType.NUMBER):
            value = self.current_token.attribute
            self._advance()
        elif self._is_token(TokenType.CHAR_CONST):
            value = self.current_token.attribute
            self._advance()
        else:
            self.error_handler.syntax_error(
                "Expected number or character constant",
                self.current_token.line, self.current_token.column
            )

        self._match(TokenType.SEMICOLON)

        # Insert into symbol table
        if name != "unknown":
            self.symbol_table.insert(SymbolEntry(
                name=name, kind=SymbolKind.CONSTANT,
                data_type=const_type, scope_level=self.symbol_table.get_scope_level(),
                line_number=line, value=value
            ))

        return ConstDeclNode(const_type, name, value, line, col)

    def _parse_var_decl(self) -> Optional[VarDeclNode]:
        """VarDecl = Type ident {',' ident} ';'."""
        self._trace("Parsing VarDecl")
        line = self.current_token.line
        col = self.current_token.column

        var_type, is_array = self._parse_type_with_array()

        name_token = self._match(TokenType.IDENT)
        if not name_token:
            self._sync_to(Synchronizer.DECLARATION_FOLLOW)
            return None

        names = [name_token.value]

        while self._is_token(TokenType.COMMA):
            self._advance()
            id_token = self._match(TokenType.IDENT)
            if id_token:
                names.append(id_token.value)

        self._match(TokenType.SEMICOLON)

        # Insert into symbol table
        scope_level = self.symbol_table.get_scope_level()
        for n in names:
            kind = SymbolKind.ARRAY if is_array else SymbolKind.VARIABLE
            self.symbol_table.insert(SymbolEntry(
                name=n, kind=kind, data_type=var_type,
                scope_level=scope_level, line_number=line, is_array=is_array
            ))

        return VarDeclNode(var_type, names, is_array, line, col)

    def _parse_class_decl(self) -> Optional[ClassDeclNode]:
        """ClassDecl = 'class' ident '{' {VarDecl} '}'."""
        self._trace("Parsing ClassDecl")
        line = self.current_token.line
        col = self.current_token.column

        self._match(TokenType.CLASS)
        name_token = self._match(TokenType.IDENT)
        name = name_token.value if name_token else "unknown"

        self.symbol_table.insert(SymbolEntry(
            name=name, kind=SymbolKind.CLASS, data_type=name,
            scope_level=self.symbol_table.get_scope_level(), line_number=line
        ))

        self._match(TokenType.LBRACE)
        self.symbol_table.open_scope(f"class_{name}")

        fields = []
        while self._is_token(TokenType.IDENT):
            field = self._parse_var_decl()
            if field:
                fields.append(field)

        self._match(TokenType.RBRACE)
        self.symbol_table.close_scope()

        return ClassDeclNode(name, fields, line, col)

    def _parse_method_decl_list(self) -> List[MethodDeclNode]:
        """MethodDeclList = {MethodDecl}."""
        self._trace("Parsing MethodDeclList")
        methods = []

        while self._is_token(TokenType.VOID, TokenType.IDENT):
            method = self._parse_method_decl()
            if method:
                methods.append(method)

        return methods

    def _parse_method_decl(self) -> Optional[MethodDeclNode]:
        """MethodDecl = (Type | 'void') ident '(' [FormPars] ')' {VarDecl} Block."""
        self._trace("Parsing MethodDecl")
        line = self.current_token.line
        col = self.current_token.column

        # Return type
        if self._is_token(TokenType.VOID):
            return_type = "void"
            self._advance()
        elif self._is_token(TokenType.IDENT):
            return_type, _ = self._parse_type_with_array()
        else:
            self.error_handler.syntax_error(
                "Expected type or 'void'",
                self.current_token.line, self.current_token.column
            )
            return None

        name_token = self._match(TokenType.IDENT)
        name = name_token.value if name_token else "unknown"

        self._match(TokenType.LPAREN)

        params = []
        if not self._is_token(TokenType.RPAREN):
            params = self._parse_form_pars()

        self._match(TokenType.RPAREN)

        # Insert method into symbol table
        self.symbol_table.insert(SymbolEntry(
            name=name, kind=SymbolKind.FUNCTION,
            data_type=return_type,
            scope_level=self.symbol_table.get_scope_level(),
            line_number=line,
            params=[p.param_type for p in params]
        ))

        self.symbol_table.open_scope(f"method_{name}")

        # Local variables
        locals_list = []
        while self._is_token(TokenType.IDENT):
            var = self._parse_var_decl()
            if var:
                locals_list.append(var)

        body = self._parse_block()

        self.symbol_table.close_scope()

        return MethodDeclNode(return_type, name, params, locals_list, body, line, col)

    def _parse_form_pars(self) -> List[ParamNode]:
        """FormPars = Type ident {',' Type ident}."""
        self._trace("Parsing FormPars")
        params = []

        ptype, is_arr = self._parse_type_with_array()
        name_token = self._match(TokenType.IDENT)
        name = name_token.value if name_token else "unknown"

        params.append(ParamNode(ptype, name, is_arr))
        self.symbol_table.insert(SymbolEntry(
            name=name, kind=SymbolKind.PARAMETER,
            data_type=ptype, scope_level=self.symbol_table.get_scope_level(),
            line_number=name_token.line if name_token else 0, is_array=is_arr
        ))

        while self._is_token(TokenType.COMMA):
            self._advance()
            ptype, is_arr = self._parse_type_with_array()
            name_token = self._match(TokenType.IDENT)
            name = name_token.value if name_token else "unknown"
            params.append(ParamNode(ptype, name, is_arr))
            self.symbol_table.insert(SymbolEntry(
                name=name, kind=SymbolKind.PARAMETER,
                data_type=ptype, scope_level=self.symbol_table.get_scope_level(),
                line_number=name_token.line if name_token else 0, is_array=is_arr
            ))

        return params

    def _parse_type(self) -> str:
        """Type = ident. Returns type name."""
        name_token = self._match(TokenType.IDENT)
        return name_token.value if name_token else "unknown"

    def _parse_type_with_array(self) -> tuple:
        """Type = ident ['[' ']']. Returns (type_name, is_array)."""
        name_token = self._match(TokenType.IDENT)
        type_name = name_token.value if name_token else "unknown"
        is_array = False

        if self._is_token(TokenType.LBRACKET):
            self._advance()
            self._match(TokenType.RBRACKET)
            is_array = True

        return type_name, is_array

    def _parse_block(self) -> Optional[BlockNode]:
        """Block = '{' {Statement} '}'."""
        self._trace("Parsing Block")
        line = self.current_token.line
        col = self.current_token.column

        self._match(TokenType.LBRACE)

        statements = []
        while not self._is_token(TokenType.RBRACE, TokenType.EOF):
            stmt = self._parse_statement()
            if stmt:
                statements.append(stmt)

        self._match(TokenType.RBRACE)

        return BlockNode(statements, line, col)

    def _parse_statement(self) -> Optional[ASTNode]:
        """Statement = various alternatives."""
        self._trace(f"Parsing Statement (current={self.current_token.type.name})")
        line = self.current_token.line
        col = self.current_token.column

        if self._is_token(TokenType.IDENT):
            # Designator statement
            designator = self._parse_designator()
            return self._parse_designator_stmt(designator, line, col)

        elif self._is_token(TokenType.IF):
            return self._parse_if_stmt(line, col)

        elif self._is_token(TokenType.WHILE):
            return self._parse_while_stmt(line, col)

        elif self._is_token(TokenType.RETURN):
            return self._parse_return_stmt(line, col)

        elif self._is_token(TokenType.READ):
            return self._parse_read_stmt(line, col)

        elif self._is_token(TokenType.PRINT):
            return self._parse_print_stmt(line, col)

        elif self._is_token(TokenType.LBRACE):
            return self._parse_block()

        elif self._is_token(TokenType.SEMICOLON):
            self._advance()
            return EmptyStmtNode()

        else:
            self.error_handler.syntax_error(
                f"Unexpected token: {self.current_token.value}",
                self.current_token.line, self.current_token.column
            )
            self._sync_to(Synchronizer.STATEMENT_FOLLOW)
            return None

    def _parse_designator_stmt(self, designator: DesignatorNode,
                                line: int, col: int) -> Optional[ASTNode]:
        """DesignatorStmt = '=' Expr ';' | ActPars ';'."""
        if self._is_token(TokenType.ASSIGN):
            self._advance()
            expr = self._parse_expr()
            self._match(TokenType.SEMICOLON)
            return AssignNode(designator, expr, line, col)
        elif self._is_token(TokenType.LPAREN):
            args = self._parse_act_pars()
            self._match(TokenType.SEMICOLON)
            return CallNode(designator, args, line, col)
        else:
            self.error_handler.syntax_error(
                "Expected '=' or '(' after designator",
                self.current_token.line, self.current_token.column
            )
            self._sync_to(Synchronizer.STATEMENT_FOLLOW)
            return None

    def _parse_if_stmt(self, line: int, col: int) -> Optional[IfNode]:
        """If = 'if' '(' Condition ')' Statement ['else' Statement]."""
        self._match(TokenType.IF)
        self._match(TokenType.LPAREN)
        condition = self._parse_condition()
        self._match(TokenType.RPAREN)
        then_stmt = self._parse_statement()

        else_stmt = None
        if self._is_token(TokenType.ELSE):
            self._advance()
            else_stmt = self._parse_statement()

        return IfNode(condition, then_stmt, else_stmt, line, col)

    def _parse_while_stmt(self, line: int, col: int) -> Optional[WhileNode]:
        """While = 'while' '(' Condition ')' Statement."""
        self._match(TokenType.WHILE)
        self._match(TokenType.LPAREN)
        condition = self._parse_condition()
        self._match(TokenType.RPAREN)
        body = self._parse_statement()
        return WhileNode(condition, body, line, col)

    def _parse_return_stmt(self, line: int, col: int) -> Optional[ReturnNode]:
        """Return = 'return' [Expr] ';'."""
        self._match(TokenType.RETURN)
        expr = None
        if not self._is_token(TokenType.SEMICOLON):
            expr = self._parse_expr()
        self._match(TokenType.SEMICOLON)
        return ReturnNode(expr, line, col)

    def _parse_read_stmt(self, line: int, col: int) -> Optional[ReadNode]:
        """Read = 'read' '(' Designator ')' ';'."""
        self._match(TokenType.READ)
        self._match(TokenType.LPAREN)
        designator = self._parse_designator()
        self._match(TokenType.RPAREN)
        self._match(TokenType.SEMICOLON)
        return ReadNode(designator, line, col)

    def _parse_print_stmt(self, line: int, col: int) -> Optional[PrintNode]:
        """Print = 'print' '(' Expr [',' number] ')' ';'."""
        self._match(TokenType.PRINT)
        self._match(TokenType.LPAREN)
        expr = self._parse_expr()
        width = None
        if self._is_token(TokenType.COMMA):
            self._advance()
            num = self._match(TokenType.NUMBER)
            if num:
                width = num.attribute
        self._match(TokenType.RPAREN)
        self._match(TokenType.SEMICOLON)
        return PrintNode(expr, width, line, col)

    def _parse_act_pars(self) -> List[ASTNode]:
        """ActPars = '(' [Expr {',' Expr}] ')'."""
        args = []
        self._match(TokenType.LPAREN)

        if not self._is_token(TokenType.RPAREN):
            args.append(self._parse_expr())
            while self._is_token(TokenType.COMMA):
                self._advance()
                args.append(self._parse_expr())

        self._match(TokenType.RPAREN)
        return args

    def _parse_condition(self) -> Optional[ConditionNode]:
        """Condition = Expr Relop Expr."""
        self._trace("Parsing Condition")
        line = self.current_token.line
        col = self.current_token.column

        left = self._parse_expr()
        relop = self._parse_relop()
        right = self._parse_expr()

        return ConditionNode(left, relop, right, line, col)

    def _parse_relop(self) -> str:
        """Relop = '==' | '!=' | '>' | '>=' | '<' | '<='."""
        relops = {
            TokenType.EQ: '==', TokenType.NE: '!=',
            TokenType.GT: '>', TokenType.GE: '>=',
            TokenType.LT: '<', TokenType.LE: '<='
        }
        if self.current_token.type in relops:
            op = relops[self.current_token.type]
            self._advance()
            return op

        self.error_handler.syntax_error(
            f"Expected relational operator, got {self.current_token.value}",
            self.current_token.line, self.current_token.column
        )
        return "=="  # Default

    def _parse_expr(self) -> Optional[ExprNode]:
        """Expr = ['-'] Term {Addop Term}."""
        self._trace("Parsing Expr")
        line = self.current_token.line
        col = self.current_token.column

        unary = False
        if self._is_token(TokenType.MINUS):
            unary = True
            self._advance()

        left = self._parse_term()
        if unary:
            expr = ExprNode('-', left, None, True, line, col)
        else:
            expr = ExprNode(None, left, None, False, line, col)

        while self._is_token(TokenType.PLUS, TokenType.MINUS):
            op = '+' if self.current_token.type == TokenType.PLUS else '-'
            self._advance()
            right = self._parse_term()
            expr = ExprNode(op, expr, right, False, line, col)

        return expr

    def _parse_term(self) -> Optional[TermNode]:
        """Term = Factor {Mulop Factor}."""
        self._trace("Parsing Term")
        line = self.current_token.line
        col = self.current_token.column

        left = self._parse_factor()
        result = TermNode(None, left, None, line, col)

        while self._is_token(TokenType.TIMES, TokenType.SLASH, TokenType.PERCENT):
            if self.current_token.type == TokenType.TIMES:
                op = '*'
            elif self.current_token.type == TokenType.SLASH:
                op = '/'
            else:
                op = '%'
            self._advance()
            right = self._parse_factor()
            result = TermNode(op, result, right, line, col)

        return result

    def _parse_factor(self) -> Optional[FactorNode]:
        """Factor = Designator [ActPars] | number | charConst | 'new' Type | '(' Expr ')'."""
        self._trace(f"Parsing Factor (current={self.current_token.type.name})")
        line = self.current_token.line
        col = self.current_token.column

        if self._is_token(TokenType.IDENT):
            designator = self._parse_designator()
            if self._is_token(TokenType.LPAREN):
                args = self._parse_act_pars()
                return CallFactorNode(designator, args, line, col)
            # Simple designator factor - wrap in a simple node
            return designator

        elif self._is_token(TokenType.NUMBER):
            value = self.current_token.attribute
            self._advance()
            return NumberNode(value, line, col)

        elif self._is_token(TokenType.CHAR_CONST):
            value = self.current_token.attribute
            self._advance()
            return CharConstNode(value, line, col)

        elif self._is_token(TokenType.NEW):
            self._advance()
            type_token = self._match(TokenType.IDENT)
            type_name = type_token.value if type_token else "unknown"
            size_expr = None
            if self._is_token(TokenType.LBRACKET):
                self._advance()
                size_expr = self._parse_expr()
                self._match(TokenType.RBRACKET)
            return NewNode(type_name, size_expr, line, col)

        elif self._is_token(TokenType.LPAREN):
            self._advance()
            expr = self._parse_expr()
            self._match(TokenType.RPAREN)
            return expr

        else:
            self.error_handler.syntax_error(
                f"Unexpected token in expression: {self.current_token.value}",
                self.current_token.line, self.current_token.column
            )
            return NumberNode(0, line, col)  # Error recovery

    def _parse_designator(self) -> Optional[DesignatorNode]:
        """Designator = ident {'.' ident | '[' Expr ']'}."""
        self._trace("Parsing Designator")
        line = self.current_token.line
        col = self.current_token.column

        name_token = self._match(TokenType.IDENT)
        name = name_token.value if name_token else "unknown"
        selectors = []

        while True:
            if self._is_token(TokenType.PERIOD):
                self._advance()
                field_token = self._match(TokenType.IDENT)
                if field_token:
                    selectors.append(field_token.value)
            elif self._is_token(TokenType.LBRACKET):
                self._advance()
                index = self._parse_expr()
                selectors.append(index)
                self._match(TokenType.RBRACKET)
            else:
                break

        return DesignatorNode(name, selectors, line, col)

    def get_trace(self) -> str:
        """Get parsing trace as string."""
        return "\n".join(self.parsing_trace)
