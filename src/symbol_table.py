"""
Symbol Table Manager for MicroJava Compiler
Implements a hash-based symbol table with nested scope support using scope stack.
"""

from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
import hashlib


class SymbolKind(Enum):
    """Kinds of symbols in MicroJava."""
    VARIABLE = "variable"
    CONSTANT = "constant"
    FUNCTION = "function"
    ARRAY = "array"
    CLASS = "class"
    PARAMETER = "parameter"
    FIELD = "field"


@dataclass
class SymbolEntry:
    """
    A single entry in the symbol table.

    Attributes:
        name: Identifier name
        kind: Symbol kind (variable, constant, function, array, class)
        data_type: Data type (int, char, user-defined type)
        scope_level: Nesting level (0 = global/universe)
        line_number: Source line where declared
        value: For constants, the constant value
        params: For functions, list of parameter types
        is_array: Whether this is an array type
        class_fields: For classes, dict of field name -> type
    """
    name: str
    kind: SymbolKind
    data_type: str
    scope_level: int
    line_number: int
    value: Any = None
    params: List[str] = field(default_factory=list)
    is_array: bool = False
    class_fields: Dict[str, str] = field(default_factory=dict)
    array_size: Optional[int] = None

    def __repr__(self) -> str:
        extra = ""
        if self.value is not None:
            extra += f", value={self.value}"
        if self.params:
            extra += f", params={self.params}"
        if self.is_array:
            extra += f", array"
        return (f"Symbol(name='{self.name}', kind={self.kind.value}, "
                f"type={self.data_type}, scope={self.scope_level}, "
                f"line={self.line_number}{extra})")


class Scope:
    """Represents a single scope level containing symbols."""

    def __init__(self, level: int, name: str = ""):
        self.level = level
        self.name = name
        self.symbols: Dict[str, SymbolEntry] = {}

    def insert(self, entry: SymbolEntry) -> bool:
        """Insert a symbol. Returns False if already exists."""
        if entry.name in self.symbols:
            return False
        self.symbols[entry.name] = entry
        return True

    def lookup(self, name: str) -> Optional[SymbolEntry]:
        """Look up a symbol in this scope only."""
        return self.symbols.get(name)

    def __repr__(self) -> str:
        return f"Scope(level={self.level}, name='{self.name}', symbols={list(self.symbols.keys())})"


class SymbolTable:
    """
    Hash-based symbol table with nested scope management.
    Uses a scope stack for handling nested scopes.
    """

    def __init__(self):
        # Scope stack: outermost scope is at index 0
        self.scopes: List[Scope] = []
        self.current_level = -1
        self._hash_table_size = 211  # Prime number for hashing

        # Insert universe scope with predeclared names
        self.open_scope("universe")
        self._insert_predeclared()

    def _hash(self, name: str) -> int:
        """Compute hash value for a symbol name."""
        return hash(name) % self._hash_table_size

    def _insert_predeclared(self):
        """Insert predeclared types and functions into universe scope."""
        predeclared = [
            ("int", SymbolKind.CLASS, "int", 0),
            ("char", SymbolKind.CLASS, "char", 0),
            ("null", SymbolKind.CONSTANT, "null", 0),
            ("ord", SymbolKind.FUNCTION, "int", 0),
            ("chr", SymbolKind.FUNCTION, "char", 0),
            ("len", SymbolKind.FUNCTION, "int", 0),
        ]
        for name, kind, dtype, line in predeclared:
            entry = SymbolEntry(
                name=name, kind=kind, data_type=dtype,
                scope_level=0, line_number=line
            )
            if name in ("ord", "chr"):
                entry.params = ["int" if name == "ord" else "char"]
            elif name == "len":
                entry.params = ["array"]
            self.scopes[0].insert(entry)

    def open_scope(self, name: str = ""):
        """Open a new nested scope."""
        self.current_level += 1
        scope = Scope(self.current_level, name)
        self.scopes.append(scope)

    def close_scope(self):
        """Close the current scope and return its symbols."""
        if self.current_level <= 0:
            return None  # Can't close universe
        closed_scope = self.scopes.pop()
        self.current_level -= 1
        return closed_scope

    def insert(self, entry: SymbolEntry) -> bool:
        """
        Insert a symbol into the current scope.
        Returns True on success, False if duplicate in current scope.
        """
        if not self.scopes:
            return False
        entry.scope_level = self.current_level
        return self.scopes[-1].insert(entry)

    def lookup(self, name: str) -> Optional[SymbolEntry]:
        """
        Look up a symbol in all scopes from innermost to outermost.
        Returns the first match found.
        """
        for scope in reversed(self.scopes):
            entry = scope.lookup(name)
            if entry:
                return entry
        return None

    def lookup_current(self, name: str) -> Optional[SymbolEntry]:
        """Look up a symbol in current scope only."""
        if not self.scopes:
            return None
        return self.scopes[-1].lookup(name)

    def is_duplicate(self, name: str) -> bool:
        """Check if a name already exists in the current scope."""
        if not self.scopes:
            return False
        return name in self.scopes[-1].symbols

    def get_current_scope_name(self) -> str:
        """Get the name of the current scope."""
        if not self.scopes:
            return ""
        return self.scopes[-1].name

    def get_scope_level(self) -> int:
        """Get current scope nesting level."""
        return self.current_level

    def dump(self) -> str:
        """Dump the entire symbol table for debugging."""
        lines = ["=" * 70, "SYMBOL TABLE DUMP", "=" * 70]
        lines.append(f"{'Name':<15} {'Kind':<12} {'Type':<10} {'Scope':>6} {'Line':>6} {'Extra':<20}")
        lines.append("-" * 70)

        for scope in self.scopes:
            scope_label = f" [SCOPE: {scope.name} (level {scope.level})]"
            lines.append(scope_label)
            for entry in scope.symbols.values():
                extra = ""
                if entry.value is not None:
                    extra += f"value={entry.value} "
                if entry.params:
                    extra += f"params={entry.params}"
                if entry.is_array:
                    extra += "array "
                lines.append(
                    f"  {entry.name:<15} {entry.kind.value:<12} "
                    f"{entry.data_type:<10} {entry.scope_level:>6} "
                    f"{entry.line_number:>6} {extra:<20}"
                )
        return "\n".join(lines)

    def dump_current_scope(self) -> str:
        """Dump only the current scope."""
        if not self.scopes:
            return "No active scope"
        scope = self.scopes[-1]
        lines = [f"--- Current Scope: {scope.name} (level {scope.level}) ---"]
        for entry in scope.symbols.values():
            lines.append(f"  {entry}")
        return "\n".join(lines)

    def get_all_symbols(self) -> List[SymbolEntry]:
        """Get all symbols across all scopes."""
        symbols = []
        for scope in self.scopes:
            symbols.extend(scope.symbols.values())
        return symbols

    def reset(self):
        """Reset symbol table to initial state (keep universe)."""
        while self.current_level > 0:
            self.close_scope()
        self.scopes[0].symbols.clear()
        self._insert_predeclared()
