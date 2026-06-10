"""
SLR(1) Parser for MicroJava Compiler
Implements LR(0) item construction, canonical collection of LR(0) items,
ACTION and GOTO tables, and shift-reduce parsing.
"""

from typing import Dict, List, Set, Tuple, Optional, FrozenSet
from dataclasses import dataclass
from token_types import Token, TokenType
from lexer import Lexer
from error_handler import ErrorHandler
from grammar import (
    AUGMENTED_GRAMMAR, AUGMENTED_START, ALL_PRODUCTIONS,
    is_terminal, is_non_terminal
)
from first_follow import FirstFollow

# Special token for end of input
EOF = 'eof'


@dataclass(frozen=True)
class LR0Item:
    """An LR(0) item: A -> alpha . beta"""
    lhs: str
    rhs: Tuple[str, ...]
    dot_pos: int

    def __repr__(self) -> str:
        rhs_list = list(self.rhs)
        rhs_list.insert(self.dot_pos, '.')
        rhs_str = ' '.join(rhs_list) if rhs_list else '.'
        return f"{self.lhs} -> {rhs_str}"

    def is_reduce(self) -> bool:
        """Check if dot is at the end (reduce item)."""
        return self.dot_pos >= len(self.rhs)

    def next_symbol(self) -> Optional[str]:
        """Get symbol after dot."""
        if self.dot_pos < len(self.rhs):
            return self.rhs[self.dot_pos]
        return None

    def advance(self) -> 'LR0Item':
        """Return new item with dot advanced by one."""
        return LR0Item(self.lhs, self.rhs, self.dot_pos + 1)

    def __hash__(self):
        return hash((self.lhs, self.rhs, self.dot_pos))


class LRParser:
    """
    SLR(1) Parser implementation.
    Constructs ACTION and GOTO tables from LR(0) items.
    """

    def __init__(self, error_handler: ErrorHandler = None):
        self.error_handler = error_handler or ErrorHandler()
        self.grammar = AUGMENTED_GRAMMAR
        self.productions = ALL_PRODUCTIONS

        # Compute FIRST and FOLLOW for SLR
        self.ff = FirstFollow(self.grammar)
        self.ff.compute_all()

        # LR(0) canonical collection
        self.states: List[FrozenSet[LR0Item]] = []
        self.state_map: Dict[FrozenSet[LR0Item], int] = {}
        self.transitions: Dict[Tuple[int, str], int] = {}

        # Parsing tables
        self.action_table: Dict[Tuple[int, str], Tuple[str, int]] = {}
        self.goto_table: Dict[Tuple[int, str], int] = {}

        # Trace
        self.parsing_trace: List[str] = []
        self.accepted = False

    def _closure(self, items: Set[LR0Item]) -> FrozenSet[LR0Item]:
        """Compute closure of a set of LR(0) items."""
        closure = set(items)
        changed = True

        while changed:
            changed = False
            for item in list(closure):
                next_sym = item.next_symbol()
                if next_sym and is_non_terminal(next_sym):
                    for rhs in self.grammar.get(next_sym, []):
                        new_item = LR0Item(next_sym, tuple(rhs), 0)
                        if new_item not in closure:
                            closure.add(new_item)
                            changed = True

        return frozenset(closure)

    def _goto(self, state: FrozenSet[LR0Item], symbol: str) -> FrozenSet[LR0Item]:
        """Compute GOTO(I, X) for a state I and symbol X."""
        moved = set()
        for item in state:
            if item.next_symbol() == symbol:
                moved.add(item.advance())
        if moved:
            return self._closure(moved)
        return frozenset()

    def build_canonical_collection(self):
        """Build the canonical collection of LR(0) items (states)."""
        # Initial state
        start_item = LR0Item(AUGMENTED_START, (list(self.grammar.keys())[1] if len(self.grammar) > 1 else 'Program',), 0)
        initial = self._closure({start_item})

        self.states = [initial]
        self.state_map = {initial: 0}

        worklist = [initial]
        idx = 0

        while idx < len(self.states):
            state = self.states[idx]

            # Collect all symbols that appear after dot
            symbols = set()
            for item in state:
                sym = item.next_symbol()
                if sym:
                    symbols.add(sym)

            for sym in symbols:
                new_state = self._goto(state, sym)
                if new_state and len(new_state) > 0:
                    if new_state not in self.state_map:
                        new_id = len(self.states)
                        self.states.append(new_state)
                        self.state_map[new_state] = new_id
                        worklist.append(new_state)
                    self.transitions[(idx, sym)] = self.state_map[new_state]

            idx += 1

    def build_tables(self):
        """Build ACTION and GOTO tables using SLR(1) method."""
        if not self.states:
            self.build_canonical_collection()

        # Get all terminals
        terminals = set()
        for rhs_list in self.grammar.values():
            for rhs in rhs_list:
                for sym in rhs:
                    if is_terminal(sym):
                        terminals.add(sym)
        terminals.add(EOF)

        # Get all non-terminals
        non_terminals = set(self.grammar.keys())

        # Production lookup for reduce actions
        # Map (lhs, rhs_tuple) -> production_number
        prod_map = {}
        for i, (lhs, rhs) in enumerate(self.productions):
            prod_map[(lhs, tuple(rhs))] = i

        for state_idx, state in enumerate(self.states):
            # For each item in the state
            for item in state:
                next_sym = item.next_symbol()

                if next_sym is None:
                    # Reduce item
                    if item.lhs == AUGMENTED_START:
                        # Accept
                        self.action_table[(state_idx, EOF)] = ('accept', 0)
                    else:
                        # Reduce action for all terminals in FOLLOW(lhs)
                        prod_num = prod_map.get((item.lhs, item.rhs), -1)
                        if prod_num >= 0:
                            follow_lhs = self.ff.follow_sets.get(item.lhs, set())
                            for term in follow_lhs:
                                if (state_idx, term) in self.action_table:
                                    # Conflict detected
                                    existing = self.action_table[(state_idx, term)]
                                    self.error_handler.add_warning(
                                        f"ACTION conflict at ({state_idx}, {term}): "
                                        f"existing={existing}, new=('reduce', {prod_num})"
                                    )
                                self.action_table[(state_idx, term)] = ('reduce', prod_num)
                else:
                    # Shift or goto
                    next_state = self.transitions.get((state_idx, next_sym))
                    if next_state is not None:
                        if is_terminal(next_sym):
                            self.action_table[(state_idx, next_sym)] = ('shift', next_state)
                        else:
                            self.goto_table[(state_idx, next_sym)] = next_state

            # EOF handling for start symbol reduction
            for item in state:
                if item.lhs == AUGMENTED_START and item.is_reduce():
                    self.action_table[(state_idx, EOF)] = ('accept', 0)

    def _token_to_terminal(self, token: Token) -> str:
        """Convert token to terminal string."""
        if token.type == TokenType.EOF:
            return EOF
        if token.type == TokenType.IDENT:
            return 'ident'
        if token.type == TokenType.NUMBER:
            return 'number'
        if token.type == TokenType.CHAR_CONST:
            return 'char_const'
        return token.value

    def parse(self, lexer: Lexer) -> bool:
        """
        Execute SLR(1) parsing.
        Returns True if input is accepted.
        """
        if not self.action_table:
            self.build_tables()

        # Stack: state numbers
        state_stack = [0]
        # Symbol stack
        symbol_stack = [EOF]

        token = lexer.get_next_token()
        terminal = self._token_to_terminal(token)

        self.parsing_trace = []
        self._trace_step(0, state_stack, symbol_stack, terminal, "Initialize")

        step = 0
        max_steps = 10000

        while step < max_steps:
            step += 1
            current_state = state_stack[-1]
            action = self.action_table.get((current_state, terminal))

            if action is None:
                # Error
                msg = f"No ACTION for state {current_state}, terminal '{terminal}'"
                self._trace_step(step, state_stack, symbol_stack, terminal, f"ERROR: {msg}")
                self.error_handler.syntax_error(
                    msg, token.line, token.column,
                    expected=f"state {current_state}", found=terminal
                )

                # Simple recovery: skip token
                token = lexer.get_next_token()
                terminal = self._token_to_terminal(token)
                if terminal == EOF:
                    return False
                continue

            action_type, action_val = action

            if action_type == 'shift':
                next_state = action_val
                state_stack.append(next_state)
                symbol_stack.append(terminal)
                self._trace_step(step, state_stack, symbol_stack, terminal,
                                f"Shift {terminal}, goto {next_state}")

                token = lexer.get_next_token()
                terminal = self._token_to_terminal(token)

            elif action_type == 'reduce':
                prod_num = action_val
                lhs, rhs = self.productions[prod_num]

                # Pop |rhs| symbols
                for _ in range(len(rhs)):
                    if len(state_stack) > 1:
                        state_stack.pop()
                    if len(symbol_stack) > 1:
                        symbol_stack.pop()

                symbol_stack.append(lhs)

                # GOTO
                new_state = self.goto_table.get((state_stack[-1], lhs))
                if new_state is None:
                    msg = f"No GOTO for state {state_stack[-1]}, non-terminal '{lhs}'"
                    self._trace_step(step, state_stack, symbol_stack, terminal, f"ERROR: {msg}")
                    return False

                state_stack.append(new_state)
                prod_str = f"{lhs} -> {' '.join(rhs) if rhs else 'epsilon'}"
                self._trace_step(step, state_stack, symbol_stack, terminal,
                                f"Reduce by {prod_str} (production {prod_num})")

            elif action_type == 'accept':
                self._trace_step(step, state_stack, symbol_stack, terminal, "ACCEPT")
                self.accepted = True
                return True

        self._trace_step(step, state_stack, symbol_stack, terminal, "REJECT: max steps")
        return False

    def _trace_step(self, step: int, state_stack: List[int],
                    symbol_stack: List[str], input_sym: str, action: str):
        """Record a parsing step."""
        states = ' '.join(str(s) for s in state_stack)
        symbols = ' '.join(symbol_stack)
        self.parsing_trace.append(
            f"Step {step:3d} | States: [{states:20s}] | Symbols: [{symbols:30s}] | "
            f"Input: {input_sym:10s} | {action}"
        )

    def format_canonical_collection(self) -> str:
        """Format the canonical collection of states."""
        if not self.states:
            self.build_canonical_collection()

        lines = ["=" * 60, "CANONICAL COLLECTION OF LR(0) ITEMS", "=" * 60]

        for i, state in enumerate(self.states):
            lines.append(f"\nState {i}:")
            for item in sorted(state, key=lambda x: (x.lhs, x.rhs, x.dot_pos)):
                lines.append(f"  {item}")

            # Show transitions
            trans = [(sym, self.transitions[(i, sym)])
                    for sym in set(s for (st, s) in self.transitions if st == i)]
            if trans:
                lines.append("  Transitions:")
                for sym, target in sorted(trans):
                    lines.append(f"    {sym} -> State {target}")

        return "\n".join(lines)

    def format_tables(self) -> str:
        """Format ACTION and GOTO tables."""
        if not self.action_table:
            self.build_tables()

        lines = ["=" * 80, "SLR(1) PARSING TABLES", "=" * 80]

        # Collect all terminals and non-terminals used
        action_terms = sorted(set(t for (_, t) in self.action_table.keys()))
        goto_nonterms = sorted(set(nt for (_, nt) in self.goto_table.keys()))

        # ACTION table
        lines.append("\n--- ACTION TABLE ---")
        header = f"{'State':>5} | " + " | ".join(f"{t:>8}" for t in action_terms)
        lines.append(header)
        lines.append("-" * len(header))

        for state_idx in range(len(self.states)):
            row = f"{state_idx:>5} |"
            for term in action_terms:
                action = self.action_table.get((state_idx, term))
                if action:
                    if action[0] == 'shift':
                        cell = f"s{action[1]}"
                    elif action[0] == 'reduce':
                        cell = f"r{action[1]}"
                    elif action[0] == 'accept':
                        cell = "acc"
                    else:
                        cell = str(action[1])
                else:
                    cell = ""
                row += f" {cell:>8}|"
            lines.append(row)

        # GOTO table
        if goto_nonterms:
            lines.append("\n--- GOTO TABLE ---")
            header = f"{'State':>5} | " + " | ".join(f"{nt:>8}" for nt in goto_nonterms)
            lines.append(header)
            lines.append("-" * len(header))

            for state_idx in range(len(self.states)):
                row = f"{state_idx:>5} |"
                for nt in goto_nonterms:
                    goto = self.goto_table.get((state_idx, nt))
                    cell = str(goto) if goto is not None else ""
                    row += f" {cell:>8}|"
                lines.append(row)

        # Production reference
        lines.append("\n--- PRODUCTIONS ---")
        for i, (lhs, rhs) in enumerate(self.productions):
            rhs_str = ' '.join(rhs) if rhs else 'epsilon'
            lines.append(f"  {i}: {lhs} -> {rhs_str}")

        return "\n".join(lines)

    def get_trace(self) -> str:
        """Get parsing trace."""
        return "\n".join(self.parsing_trace)
