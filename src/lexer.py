"""
Lexical Analyzer for MicroJava Compiler
Implements a scanner with double buffering mechanism.
Reads source code character-by-character and produces a token stream.
"""

import os
from typing import Optional, Tuple, List, Any
from token_types import Token, TokenType, KEYWORDS


# Buffer size for double buffering
BUFFER_SIZE = 4096


class LexerError(Exception):
    """Exception raised for lexical errors."""

    def __init__(self, message: str, line: int, column: int):
        self.message = message
        self.line = line
        self.column = column
        super().__init__(f"Lexer Error at line {line}, col {column}: {message}")


class DoubleBuffer:
    """
    Double buffer for efficient character reading.
    Uses two buffers that are loaded alternately to avoid EOF checking
    on every character access.
    """

    def __init__(self, source: str):
        self.source = source
        self.source_len = len(source)
        self.buffer1 = [''] * BUFFER_SIZE
        self.buffer2 = [''] * BUFFER_SIZE
        self.current_buffer = self.buffer1
        self.buffer_start = 0
        self.forward = 0
        self._load_buffer(self.buffer1, 0)

    def _load_buffer(self, buffer: List[str], start: int) -> bool:
        """Load buffer with characters from source starting at position."""
        self.buffer_start = start
        if start >= self.source_len:
            buffer[0] = '\0'  # EOF marker
            return False
        end = min(start + BUFFER_SIZE - 1, self.source_len)
        length = end - start
        for i in range(length):
            buffer[i] = self.source[start + i]
        buffer[length] = '\0'  # Sentinel at end
        return True

    def get_char(self) -> str:
        """Get current character and advance forward pointer."""
        idx = self.forward - self.buffer_start
        ch = self.current_buffer[idx]

        if ch == '\0':
            # End of current buffer, try to load next
            if self.current_buffer is self.buffer1:
                if not self._load_buffer(self.buffer2, self.buffer_start + BUFFER_SIZE - 1):
                    return '\0'
                self.current_buffer = self.buffer2
            else:
                if not self._load_buffer(self.buffer1, self.buffer_start + BUFFER_SIZE - 1):
                    return '\0'
                self.current_buffer = self.buffer1
            self.forward = self.buffer_start
            idx = 0
            ch = self.current_buffer[idx]

        self.forward += 1
        return ch

    def peek_char(self) -> str:
        """Peek at current character without advancing."""
        idx = self.forward - self.buffer_start
        ch = self.current_buffer[idx]

        if ch == '\0':
            save_forward = self.forward
            save_buffer = self.current_buffer
            save_start = self.buffer_start

            if self.current_buffer is self.buffer1:
                self._load_buffer(self.buffer2, self.buffer_start + BUFFER_SIZE - 1)
                self.current_buffer = self.buffer2
            else:
                self._load_buffer(self.buffer1, self.buffer_start + BUFFER_SIZE - 1)
                self.current_buffer = self.buffer1

            if self.current_buffer[0] != '\0':
                ch = self.current_buffer[0]

            # Restore state
            self.forward = save_forward
            self.current_buffer = save_buffer
            self.buffer_start = save_start

        return ch

    def retract(self) -> None:
        """Move forward pointer back by one."""
        self.forward -= 1


class Lexer:
    """
    Lexical Analyzer for MicroJava.
    Scans source code and produces tokens on demand.
    """

    def __init__(self, source: str, error_handler=None):
        self.buffer = DoubleBuffer(source)
        self.line = 1
        self.column = 1
        self.error_handler = error_handler
        self.tokens: List[Token] = []
        self.token_index = 0
        self._eof_reached = False

    @classmethod
    def from_file(cls, filepath: str, error_handler=None) -> 'Lexer':
        """Create a lexer from a file path."""
        with open(filepath, 'r', encoding='utf-8') as f:
            source = f.read()
        return cls(source, error_handler)

    @classmethod
    def from_string(cls, source: str, error_handler=None) -> 'Lexer':
        """Create a lexer from a source string."""
        return cls(source, error_handler)

    def _advance_position(self, ch: str) -> None:
        """Update line and column counters."""
        if ch == '\n':
            self.line += 1
            self.column = 1
        elif ch == '\t':
            self.column += 4 - (self.column - 1) % 4
        elif ch != '\0':
            self.column += 1

    def _error(self, message: str) -> Token:
        """Report a lexical error."""
        err_line = self.line
        err_col = self.column
        if self.error_handler:
            self.error_handler.add_error('LEXICAL', message, err_line, err_col)
        # Return invalid token and attempt recovery
        ch = self.buffer.get_char()
        self._advance_position(ch)
        return Token(TokenType.INVALID, ch, None, err_line, err_col)

    def get_next_token(self) -> Token:
        """Get the next token from the source (on-demand)."""
        if self._eof_reached:
            return Token(TokenType.EOF, "", None, self.line, self.column)

        return self._scan_token()

    def _scan_token(self) -> Token:
        """Core scanning logic - returns the next token."""
        while True:
            start_line = self.line
            start_col = self.column
            ch = self.buffer.get_char()

            if ch == '\0':
                self._eof_reached = True
                return Token(TokenType.EOF, "", None, start_line, start_col)

            self._advance_position(ch)

            # Skip whitespace
            if ch in ' \t\r\n':
                continue

            # Skip comments
            if ch == '/':
                next_ch = self.buffer.peek_char()
                if next_ch == '/':
                    # Line comment - skip to end of line
                    self.buffer.get_char()  # consume second '/'
                    self._advance_position('/')
                    while True:
                        c = self.buffer.get_char()
                        self._advance_position(c)
                        if c == '\n' or c == '\0':
                            break
                    continue
                else:
                    return Token(TokenType.SLASH, "/", None, start_line, start_col)

            # Identifiers and keywords
            if ch.isalpha() or ch == '_':
                return self._read_identifier(ch, start_line, start_col)

            # Numbers
            if ch.isdigit():
                return self._read_number(ch, start_line, start_col)

            # Character constants
            if ch == "'":
                return self._read_char_const(start_line, start_col)

            # Operators and delimiters (single char)
            single_char_tokens = {
                '+': TokenType.PLUS,
                '-': TokenType.MINUS,
                '*': TokenType.TIMES,
                '%': TokenType.PERCENT,
                '(': TokenType.LPAREN,
                ')': TokenType.RPAREN,
                '[': TokenType.LBRACKET,
                ']': TokenType.RBRACKET,
                '{': TokenType.LBRACE,
                '}': TokenType.RBRACE,
                ';': TokenType.SEMICOLON,
                ',': TokenType.COMMA,
                '.': TokenType.PERIOD,
            }
            if ch in single_char_tokens:
                return Token(single_char_tokens[ch], ch, None, start_line, start_col)

            # Two-character operators
            if ch == '=':
                if self.buffer.peek_char() == '=':
                    self.buffer.get_char()
                    self._advance_position('=')
                    return Token(TokenType.EQ, "==", None, start_line, start_col)
                return Token(TokenType.ASSIGN, "=", None, start_line, start_col)

            if ch == '!':
                if self.buffer.peek_char() == '=':
                    self.buffer.get_char()
                    self._advance_position('=')
                    return Token(TokenType.NE, "!=", None, start_line, start_col)
                return self._error(f"Unexpected character: '{ch}' (did you mean '!='?)")

            if ch == '>':
                if self.buffer.peek_char() == '=':
                    self.buffer.get_char()
                    self._advance_position('=')
                    return Token(TokenType.GE, ">=", None, start_line, start_col)
                return Token(TokenType.GT, ">", None, start_line, start_col)

            if ch == '<':
                if self.buffer.peek_char() == '=':
                    self.buffer.get_char()
                    self._advance_position('=')
                    return Token(TokenType.LE, "<=", None, start_line, start_col)
                return Token(TokenType.LT, "<", None, start_line, start_col)

            # Invalid character
            return self._error(f"Invalid character: '{ch}' (ASCII {ord(ch)})")

    def _read_identifier(self, first_char: str, line: int, col: int) -> Token:
        """Read an identifier or keyword."""
        lexeme = first_char
        while True:
            ch = self.buffer.peek_char()
            if ch.isalnum() or ch == '_':
                self.buffer.get_char()
                self._advance_position(ch)
                lexeme += ch
            else:
                break

        # Check if keyword
        token_type = KEYWORDS.get(lexeme, TokenType.IDENT)
        return Token(token_type, lexeme, lexeme if token_type == TokenType.IDENT else None, line, col)

    def _read_number(self, first_digit: str, line: int, col: int) -> Token:
        """Read a numeric literal."""
        lexeme = first_digit
        while True:
            ch = self.buffer.peek_char()
            if ch.isdigit():
                self.buffer.get_char()
                self._advance_position(ch)
                lexeme += ch
            else:
                break

        # Check for invalid identifier starting with digit
        if self.buffer.peek_char().isalpha() or self.buffer.peek_char() == '_':
            return self._error(f"Invalid identifier starting with digit: '{lexeme}'")

        try:
            value = int(lexeme)
            if value > 2147483647:  # Max int32
                return self._error(f"Integer literal too large: '{lexeme}'")
            return Token(TokenType.NUMBER, lexeme, value, line, col)
        except ValueError:
            return self._error(f"Invalid number: '{lexeme}'")

    def _read_char_const(self, line: int, col: int) -> Token:
        """Read a character constant like 'x' or '\n'."""
        ch = self.buffer.get_char()
        self._advance_position(ch)

        if ch == '\0':
            return self._error("Unterminated character constant (EOF)")
        if ch == "'":
            return self._error("Empty character constant")

        # Handle escape sequences
        if ch == '\\':
            esc_ch = self.buffer.get_char()
            self._advance_position(esc_ch)
            escape_map = {'n': '\n', 't': '\t', 'r': '\r', '\\': '\\', "'": "'"}
            if esc_ch in escape_map:
                ch = escape_map[esc_ch]
            else:
                return self._error(f"Unknown escape sequence: '\\{esc_ch}'")

        # Expect closing quote
        close = self.buffer.get_char()
        self._advance_position(close)
        if close != "'":
            # Try to recover
            self.buffer.retract()
            return self._error(f"Unterminated character constant: '{ch}'")

        return Token(TokenType.CHAR_CONST, f"'{ch}'", ord(ch), line, col)

    def scan_all(self) -> List[Token]:
        """Scan all tokens from source (useful for testing/display)."""
        tokens = []
        while True:
            token = self.get_next_token()
            tokens.append(token)
            if token.type == TokenType.EOF:
                break
        self.tokens = tokens
        return tokens

    def get_token_stream(self) -> List[Tuple[str, Any]]:
        """Get the full token stream as (Token, Attribute) pairs."""
        if not self.tokens:
            self.scan_all()
        return [t.to_tuple() for t in self.tokens]

    def print_token_stream(self) -> str:
        """Format token stream as a readable string."""
        if not self.tokens:
            self.scan_all()
        lines = ["=" * 60, "TOKEN STREAM", "=" * 60]
        lines.append(f"{'Token':<20} {'Attribute':<20} {'Line':>6} {'Col':>6}")
        lines.append("-" * 60)
        for t in self.tokens:
            attr = t.attribute if t.attribute is not None else t.value
            lines.append(f"{t.type.name:<20} {str(attr):<20} {t.line:>6} {t.column:>6}")
        return "\n".join(lines)
