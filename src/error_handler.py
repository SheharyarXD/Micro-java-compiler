"""
Error Handler for MicroJava Compiler
Handles lexical, syntactic, and semantic errors with recovery mechanisms.
"""

from enum import Enum, auto
from dataclasses import dataclass, field
from typing import List, Optional, Set, Dict, Any
from token_types import Token, TokenType


class ErrorType(Enum):
    """Types of compilation errors."""
    LEXICAL = "Lexical"
    SYNTAX = "Syntax"
    SEMANTIC = "Semantic"


class ErrorSeverity(Enum):
    """Severity levels for errors."""
    ERROR = "Error"
    WARNING = "Warning"


@dataclass
class CompilerError:
    """A single compilation error."""
    error_type: ErrorType
    message: str
    line: int
    column: int
    severity: ErrorSeverity = ErrorSeverity.ERROR
    context: str = ""

    def __str__(self) -> str:
        return (f"{self.severity.value} [{self.error_type.value}] "
                f"at line {self.line}, col {self.column}: {self.message}")

    def to_dict(self) -> dict:
        return {
            "type": self.error_type.value,
            "severity": self.severity.value,
            "message": self.message,
            "line": self.line,
            "column": self.column,
            "context": self.context
        }


class ErrorHandler:
    """
    Centralized error handling for the compiler.
    Supports panic-mode recovery and error synchronization.
    """

    def __init__(self):
        self.errors: List[CompilerError] = []
        self.error_count: Dict[ErrorType, int] = {t: 0 for t in ErrorType}
        self.warning_count = 0
        self.max_errors = 50  # Stop after too many errors
        self.panic_mode = False
        self.synchronization_tokens: Set[str] = set()

    def add_error(self, error_type: str, message: str, line: int = 0,
                  column: int = 0, context: str = ""):
        """Add an error to the error list."""
        try:
            et = ErrorType[error_type.upper()]
        except KeyError:
            et = ErrorType.SYNTAX

        error = CompilerError(
            error_type=et,
            message=message,
            line=line,
            column=column,
            severity=ErrorSeverity.ERROR,
            context=context
        )
        self.errors.append(error)
        self.error_count[et] += 1
        self.panic_mode = True

    def add_warning(self, message: str, line: int = 0, column: int = 0):
        """Add a warning."""
        error = CompilerError(
            error_type=ErrorType.SEMANTIC,
            message=message,
            line=line,
            column=column,
            severity=ErrorSeverity.WARNING
        )
        self.errors.append(error)
        self.warning_count += 1

    def lexical_error(self, message: str, line: int, column: int):
        """Report a lexical error."""
        self.add_error('LEXICAL', message, line, column)

    def syntax_error(self, message: str, line: int, column: int,
                     expected: str = "", found: str = ""):
        """Report a syntax error."""
        context = ""
        if expected or found:
            context = f"Expected: {expected}, Found: {found}"
        self.add_error('SYNTAX', message, line, column, context)

    def semantic_error(self, message: str, line: int, column: int):
        """Report a semantic error."""
        self.add_error('SEMANTIC', message, line, column)

    def set_synchronization_tokens(self, tokens: Set[str]):
        """Set tokens for panic-mode recovery."""
        self.synchronization_tokens = tokens

    def should_recover(self, token: Token) -> bool:
        """Check if token is a synchronization point."""
        return token.type.name.lower() in self.synchronization_tokens or \
               token.value in self.synchronization_tokens

    def clear_panic(self):
        """Clear panic mode after successful recovery."""
        self.panic_mode = False

    def has_errors(self) -> bool:
        """Check if any errors were reported."""
        return any(c > 0 for c in self.error_count.values())

    def get_errors(self, error_type: ErrorType = None) -> List[CompilerError]:
        """Get all errors, optionally filtered by type."""
        if error_type:
            return [e for e in self.errors if e.error_type == error_type]
        return [e for e in self.errors if e.severity == ErrorSeverity.ERROR]

    def get_warnings(self) -> List[CompilerError]:
        """Get all warnings."""
        return [e for e in self.errors if e.severity == ErrorSeverity.WARNING]

    def error_summary(self) -> str:
        """Generate error summary report."""
        lines = ["\n" + "=" * 60, "COMPILATION ERROR SUMMARY", "=" * 60]

        if not self.has_errors() and not self.warning_count:
            lines.append("No errors or warnings found.")
            return "\n".join(lines)

        # Group errors by type
        for et in ErrorType:
            type_errors = [e for e in self.errors if e.error_type == et]
            if type_errors:
                lines.append(f"\n--- {et.value} Errors ({len(type_errors)}) ---")
                for e in type_errors:
                    lines.append(f"  Line {e.line:4}, Col {e.column:3}: {e.message}")

        if self.warning_count > 0:
            lines.append(f"\n--- Warnings ({self.warning_count}) ---")
            for w in self.get_warnings():
                lines.append(f"  Line {w.line:4}, Col {w.column:3}: {w.message}")

        lines.append("\n" + "-" * 40)
        total = sum(self.error_count.values())
        lines.append(f"Total Errors: {total}")
        lines.append(f"  Lexical:  {self.error_count[ErrorType.LEXICAL]}")
        lines.append(f"  Syntax:   {self.error_count[ErrorType.SYNTAX]}")
        lines.append(f"  Semantic: {self.error_count[ErrorType.SEMANTIC]}")
        lines.append(f"Warnings: {self.warning_count}")

        return "\n".join(lines)

    def report(self) -> str:
        """Full error report."""
        if not self.errors:
            return "No errors or warnings."

        lines = ["\n" + "=" * 70, "ERROR REPORT", "=" * 70]
        for i, error in enumerate(self.errors, 1):
            lines.append(f"\n[{i}] {error}")
            if error.context:
                lines.append(f"    Context: {error.context}")

        lines.append("\n" + self.error_summary())
        return "\n".join(lines)

    def reset(self):
        """Clear all errors."""
        self.errors = []
        self.error_count = {t: 0 for t in ErrorType}
        self.warning_count = 0
        self.panic_mode = False

    def too_many_errors(self) -> bool:
        """Check if error limit reached."""
        return sum(self.error_count.values()) >= self.max_errors


class Synchronizer:
    """
    Synchronization sets for error recovery in different parsers.
    """

    # Synchronization tokens for panic-mode recovery
    STATEMENT_FOLLOW = {';', '}', 'if', 'while', 'read', 'print', 'return',
                        'ident', '{', 'eof'}

    BLOCK_FOLLOW = {'}', 'if', 'else', 'while', 'read', 'print', 'return',
                    'ident', '{', ';', 'void', 'final', 'class', 'program', 'eof'}

    DECLARATION_FOLLOW = {';', '{', '}', 'void', 'final', 'class', 'program', 'eof'}

    EXPRESSION_FOLLOW = {')', ';', ',', ']', '==', '!=', '>', '>=', '<', '<='}

    @classmethod
    def get_sync_set(cls, context: str) -> Set[str]:
        """Get synchronization set for a given context."""
        sets = {
            'statement': cls.STATEMENT_FOLLOW,
            'block': cls.BLOCK_FOLLOW,
            'declaration': cls.DECLARATION_FOLLOW,
            'expression': cls.EXPRESSION_FOLLOW,
        }
        return sets.get(context, cls.STATEMENT_FOLLOW)
