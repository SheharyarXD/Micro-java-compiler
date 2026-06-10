"""
Non-Recursive Predictive Parser (LL(1)) for MicroJava Compiler
Implements a table-driven parser using an explicit stack.
"""

from typing import List, Optional, Tuple, Dict
from token_types import Token, TokenType
from lexer import Lexer
from first_follow import FirstFollow, LL1Table
from error_handler import ErrorHandler, Synchronizer
from grammar import LL1_GRAMMAR


class PredictiveParser:
    """
    LL(1) Predictive Parser using explicit stack.
    Non-recursive implementation with parsing table.
    """

    def __init__(self, lexer: Lexer, error_handler: ErrorHandler = None):
        self.lexer = lexer
        self.error_handler = error_handler or ErrorHandler()
        self.ff = FirstFollow(LL1_GRAMMAR)
        self.ff.compute_all()
        self.ll1_table = LL1Table(LL1_GRAMMAR, self.ff)
        self.ll1_table.build()

        # Stack contains (symbol, tree_node_info) tuples
        self.stack: List[str] = []
        self.parse_tree = []
        self.parsing_trace: List[str] = []
        self.errors = []
        self.accepted = False

    def _trace(self, action: str):
        """Record a parsing action."""
        stack_str = ' '.join(self.stack) if self.stack else "empty"
        self.parsing_trace.append(f"Stack: [{stack_str}] | Action: {action}")

    def _get_terminal_from_token(self, token: Token) -> str:
        """Convert token to terminal symbol string."""
        if token.type == TokenType.EOF:
            return 'eof'
        if token.type == TokenType.IDENT:
            return 'ident'
        if token.type == TokenType.NUMBER:
            return 'number'
        if token.type == TokenType.CHAR_CONST:
            return 'char_const'
        # For keywords and operators, use the token value
        if token.type in (TokenType.PROGRAM, TokenType.CLASS, TokenType.IF,
                          TokenType.ELSE, TokenType.WHILE, TokenType.READ,
                          TokenType.PRINT, TokenType.RETURN, TokenType.NEW,
                          TokenType.VOID, TokenType.FINAL):
            return token.value
        return token.value

    def parse(self) -> bool:
        """
        Execute LL(1) parsing algorithm.
        Returns True if input is accepted, False otherwise.
        """
        # Initialize stack with EOF and start symbol
        self.stack = ['eof', 'Program']
        token = self.lexer.get_next_token()
        terminal = self._get_terminal_from_token(token)

        self._trace("Initialize: stack=[eof, Program]")

        step = 0
        max_steps = 10000

        while step < max_steps:
            step += 1

            if not self.stack:
                self._trace("ERROR: Stack empty unexpectedly")
                return False

            top = self.stack[-1]

            # If top is a terminal
            if self._is_terminal(top):
                if top == terminal:
                    # Match found
                    self.stack.pop()
                    self._trace(f"Match: {terminal}")

                    if terminal == 'eof':
                        self._trace("ACCEPT: Input parsed successfully")
                        self.accepted = True
                        return True

                    # Get next token
                    token = self.lexer.get_next_token()
                    terminal = self._get_terminal_from_token(token)
                else:
                    # Mismatch error
                    msg = f"Terminal mismatch: expected '{top}', found '{terminal}'"
                    self._trace(f"ERROR: {msg}")
                    self.error_handler.syntax_error(
                        msg, token.line, token.column,
                        expected=top, found=terminal
                    )
                    self.errors.append(msg)

                    # Panic-mode recovery: pop terminal and continue
                    self.stack.pop()
            else:
                # Top is non-terminal: consult parsing table
                production = self.ll1_table.get_entry(top, terminal)

                if production is not None:
                    self.stack.pop()
                    if production:  # Not epsilon
                        # Push production RHS in reverse order
                        for symbol in reversed(production):
                            self.stack.append(symbol)
                        prod_str = ' '.join(production)
                        self._trace(f"Apply: {top} -> {prod_str}")
                    else:
                        self._trace(f"Apply: {top} -> epsilon")
                else:
                    # No table entry - syntax error
                    msg = f"No production for {top} with lookahead '{terminal}'"
                    self._trace(f"ERROR: {msg}")
                    self.error_handler.syntax_error(
                        msg, token.line, token.column,
                        expected=top, found=terminal
                    )
                    self.errors.append(msg)

                    # Panic-mode recovery: skip tokens until sync token
                    sync_set = Synchronizer.get_sync_set('statement')
                    sync_set.update(self.ff.follow_sets.get(top, set()))

                    while terminal not in sync_set and terminal != 'eof':
                        token = self.lexer.get_next_token()
                        terminal = self._get_terminal_from_token(token)

                    # If stack top is in follow set, pop it
                    if terminal in self.ff.follow_sets.get(top, set()):
                        self.stack.pop()
                        self._trace(f"Recovery: popped {top} (in FOLLOW)")

        self._trace("REJECT: Maximum steps exceeded")
        return False

    def _is_terminal(self, symbol: str) -> bool:
        """Check if symbol is a terminal."""
        return symbol in ('program', 'class', 'if', 'else', 'while', 'read',
                         'print', 'return', 'new', 'void', 'final', 'ident',
                         'number', 'char_const', '+', '-', '*', '/', '%',
                         '==', '!=', '>', '>=', '<', '<=', '=', '(', ')',
                         '[', ']', '{', '}', ';', ',', '.', 'eof') or \
               symbol == ''

    def get_first_follow(self) -> str:
        """Get formatted FIRST and FOLLOW sets."""
        return self.ff.format_sets()

    def get_parsing_table(self) -> str:
        """Get formatted LL(1) parsing table."""
        return self.ll1_table.format_table()

    def get_trace(self) -> str:
        """Get parsing trace."""
        return "\n".join(self.parsing_trace)

    def is_ll1(self) -> Tuple[bool, List[str]]:
        """Check if grammar is LL(1)."""
        return self.ff.is_ll1()
