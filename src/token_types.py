"""
Token Module for MicroJava Compiler
Defines all token types and the Token class used throughout the compiler.
"""

from enum import Enum, auto
from dataclasses import dataclass
from typing import Optional, Any


class TokenType(Enum):
    """Enumeration of all token types in MicroJava."""

    # Keywords
    PROGRAM = "program"
    CLASS = "class"
    IF = "if"
    ELSE = "else"
    WHILE = "while"
    READ = "read"
    PRINT = "print"
    RETURN = "return"
    NEW = "new"
    VOID = "void"
    FINAL = "final"

    # Identifiers and literals
    IDENT = "ident"
    NUMBER = "number"
    CHAR_CONST = "char_const"

    # Operators
    PLUS = "+"
    MINUS = "-"
    TIMES = "*"
    SLASH = "/"
    PERCENT = "%"
    EQ = "=="
    NE = "!="
    GT = ">"
    GE = ">="
    LT = "<"
    LE = "<="
    ASSIGN = "="

    # Delimiters
    LPAREN = "("
    RPAREN = ")"
    LBRACKET = "["
    RBRACKET = "]"
    LBRACE = "{"
    RBRACE = "}"
    SEMICOLON = ";"
    COMMA = ","
    PERIOD = "."

    # Special
    EOF = "eof"
    INVALID = "invalid"


# Set of keywords for fast lookup
KEYWORDS = {
    "program": TokenType.PROGRAM,
    "class": TokenType.CLASS,
    "if": TokenType.IF,
    "else": TokenType.ELSE,
    "while": TokenType.WHILE,
    "read": TokenType.READ,
    "print": TokenType.PRINT,
    "return": TokenType.RETURN,
    "new": TokenType.NEW,
    "void": TokenType.VOID,
    "final": TokenType.FINAL,
}


@dataclass
class Token:
    """
    Represents a token in the MicroJava language.

    Attributes:
        type: The TokenType of this token
        value: The string value (lexeme) from source code
        attribute: Additional semantic information (e.g., numeric value)
        line: Line number in source (1-based)
        column: Column number in source (1-based)
    """
    type: TokenType
    value: str
    attribute: Any = None
    line: int = 0
    column: int = 0

    def __repr__(self) -> str:
        attr_str = f", attr={self.attribute}" if self.attribute is not None else ""
        return (f"Token({self.type.name}, value='{self.value}'{attr_str}, "
                f"line={self.line}, col={self.column})")

    def to_tuple(self) -> tuple:
        """Return (Token, Attribute) pair format."""
        return (self.type.name, self.attribute if self.attribute is not None else self.value)
