"""
FIRST and FOLLOW Sets Computation for MicroJava Grammar
Implements algorithms to compute FIRST and FOLLOW sets for LL(1) parsing.
"""

from typing import Dict, Set, List, Tuple, Optional
from grammar import (
    LL1_GRAMMAR, AUGMENTED_GRAMMAR, AUGMENTED_START,
    TERMINALS, NON_TERMINALS, is_terminal, is_non_terminal,
    get_rhs_first, ALL_PRODUCTIONS, get_production_number
)

# Epsilon representation
EPSILON = ''
EOF = 'eof'


class FirstFollow:
    """Computes FIRST and FOLLOW sets for a grammar."""

    def __init__(self, grammar=None):
        self.grammar = grammar or LL1_GRAMMAR
        self.first_sets: Dict[str, Set[str]] = {}
        self.follow_sets: Dict[str, Set[str]] = {}
        self.non_terminals = set(self.grammar.keys())
        self.terminals = TERMINALS.copy()
        self.terminals.add(EOF)

    def compute_all(self):
        """Compute all FIRST and FOLLOW sets."""
        self.compute_first()
        self.compute_follow()
        return self.first_sets, self.follow_sets

    def first(self, symbols: List[str]) -> Set[str]:
        """Compute FIRST set for a sequence of symbols."""
        result = set()
        all_epsilon = True

        for symbol in symbols:
            if is_terminal(symbol):
                result.add(symbol)
                all_epsilon = False
                break
            elif is_non_terminal(symbol):
                sym_first = self.first_of(symbol)
                result.update(sym_first - {EPSILON})
                if EPSILON not in sym_first:
                    all_epsilon = False
                    break

        if all_epsilon:
            result.add(EPSILON)

        return result

    def first_of(self, symbol: str) -> Set[str]:
        """Get FIRST set of a single symbol."""
        if is_terminal(symbol):
            return {symbol}
        return self.first_sets.get(symbol, set())

    def follow_of(self, symbol: str) -> Set[str]:
        """Get FOLLOW set of a non-terminal."""
        return self.follow_sets.get(symbol, set())

    def compute_first(self):
        """Compute FIRST sets for all non-terminals."""
        # Initialize
        for nt in self.non_terminals:
            self.first_sets[nt] = set()

        # Add terminals to their own FIRST sets
        for t in self.terminals:
            self.first_sets[t] = {t}

        # Iteratively compute until no changes
        changed = True
        while changed:
            changed = False
            for lhs, productions in self.grammar.items():
                for rhs in productions:
                    if not rhs:  # epsilon production
                        if EPSILON not in self.first_sets[lhs]:
                            self.first_sets[lhs].add(EPSILON)
                            changed = True
                    else:
                        first_of_rhs = self.first(rhs)
                        old_size = len(self.first_sets[lhs])
                        self.first_sets[lhs].update(first_of_rhs)
                        if len(self.first_sets[lhs]) > old_size:
                            changed = True

    def compute_follow(self):
        """Compute FOLLOW sets for all non-terminals."""
        # Initialize
        for nt in self.non_terminals:
            self.follow_sets[nt] = set()

        # Add $ (eof) to FOLLOW of start symbol
        # Use augmented start if present, otherwise find the regular start
        if AUGMENTED_START in self.non_terminals:
            self.follow_sets[AUGMENTED_START].add(EOF)
        else:
            # Find the first non-terminal that could be the start
            for nt in sorted(self.non_terminals):
                if nt == 'Program':
                    self.follow_sets[nt].add(EOF)
                    break

        # Iteratively compute until no changes
        changed = True
        while changed:
            changed = False
            for lhs, productions in self.grammar.items():
                for rhs in productions:
                    for i, symbol in enumerate(rhs):
                        if is_non_terminal(symbol):
                            # Everything after symbol in this production
                            beta = rhs[i + 1:]
                            old_size = len(self.follow_sets[symbol])

                            if beta:
                                first_beta = self.first(beta)
                                self.follow_sets[symbol].update(first_beta - {EPSILON})
                                if EPSILON in first_beta:
                                    self.follow_sets[symbol].update(self.follow_sets[lhs])
                            else:
                                self.follow_sets[symbol].update(self.follow_sets[lhs])

                            if len(self.follow_sets[symbol]) > old_size:
                                changed = True

    def format_sets(self) -> str:
        """Format FIRST and FOLLOW sets as readable string."""
        lines = ["=" * 60, "FIRST AND FOLLOW SETS", "=" * 60]

        lines.append("\n--- FIRST SETS ---")
        for nt in sorted(self.non_terminals):
            first = self.first_sets.get(nt, set())
            first_str = ', '.join(sorted(f if f else 'epsilon' for f in first))
            lines.append(f"FIRST({nt}) = {{ {first_str} }}")

        lines.append("\n--- FOLLOW SETS ---")
        for nt in sorted(self.non_terminals):
            follow = self.follow_sets.get(nt, set())
            follow_str = ', '.join(sorted(f if f else 'epsilon' for f in follow))
            lines.append(f"FOLLOW({nt}) = {{ {follow_str} }}")

        return '\n'.join(lines)

    def is_ll1(self) -> Tuple[bool, List[str]]:
        """
        Check if grammar is LL(1).
        Returns (is_ll1, list of conflicts).
        """
        conflicts = []

        for lhs, productions in self.grammar.items():
            for i in range(len(productions)):
                for j in range(i + 1, len(productions)):
                    pi, pj = productions[i], productions[j]

                    first_i = self.first(pi)
                    first_j = self.first(pj)

                    # Check if FIRST sets intersect
                    intersection = (first_i - {EPSILON}) & (first_j - {EPSILON})
                    if intersection:
                        conflicts.append(
                            f"FIRST/FIRST conflict for {lhs}: "
                            f"{' '.join(pi) if pi else 'epsilon'} vs "
                            f"{' '.join(pj) if pj else 'epsilon'} "
                            f"intersection={intersection}"
                        )

                    # If both can derive epsilon, check FOLLOW
                    if EPSILON in first_i and EPSILON in first_j:
                        follow_lhs = self.follow_sets.get(lhs, set())
                        conflicts.append(
                            f"EPSILON conflict for {lhs}: "
                            f"both can derive epsilon, FOLLOW({lhs})={follow_lhs}"
                        )

        return len(conflicts) == 0, conflicts


class LL1Table:
    """Constructs and represents an LL(1) Parsing Table."""

    def __init__(self, grammar=None, first_follow=None):
        self.grammar = grammar or LL1_GRAMMAR
        self.ff = first_follow or FirstFollow(self.grammar)
        if not self.ff.first_sets:
            self.ff.compute_all()
        self.table: Dict[Tuple[str, str], List[str]] = {}
        self.conflicts: List[str] = []

    def build(self) -> Dict[Tuple[str, str], List[str]]:
        """Build the LL(1) parsing table."""
        self.table = {}
        self.conflicts = []

        for lhs, productions in self.grammar.items():
            for rhs in productions:
                first_rhs = self.ff.first(rhs)

                for terminal in first_rhs:
                    if terminal == EPSILON:
                        continue
                    key = (lhs, terminal)
                    if key in self.table:
                        self.conflicts.append(
                            f"Conflict at M[{lhs}, {terminal}]: "
                            f"existing={self.table[key]}, new={rhs}"
                        )
                    self.table[key] = rhs

                # If epsilon in FIRST(rhs), add for all FOLLOW(lhs)
                if EPSILON in first_rhs:
                    for terminal in self.ff.follow_sets.get(lhs, set()):
                        key = (lhs, terminal)
                        if key in self.table:
                            self.conflicts.append(
                                f"Conflict at M[{lhs}, {terminal}] "
                                f"(epsilon): existing={self.table[key]}, new={rhs}"
                            )
                        self.table[key] = rhs

        return self.table

    def get_entry(self, non_terminal: str, terminal: str) -> Optional[List[str]]:
        """Get table entry for (non_terminal, terminal)."""
        return self.table.get((non_terminal, terminal))

    def has_entry(self, non_terminal: str, terminal: str) -> bool:
        """Check if table has an entry for (non_terminal, terminal)."""
        return (non_terminal, terminal) in self.table

    def format_table(self) -> str:
        """Format the LL(1) table as a readable string."""
        lines = ["=" * 80, "LL(1) PARSING TABLE", "=" * 80]

        # Collect all terminals used in the table
        terminals_used = sorted(set(t for _, t in self.table.keys()))
        non_terminals_used = sorted(set(nt for nt, _ in self.table.keys()))

        # Header
        header = f"{'Non-Terminal':<20}"
        for t in terminals_used:
            header += f" {t:<15}"
        lines.append(header)
        lines.append("-" * (20 + 16 * len(terminals_used)))

        # Rows
        for nt in non_terminals_used:
            row = f"{nt:<20}"
            for t in terminals_used:
                entry = self.table.get((nt, t), [])
                if entry:
                    cell = ' '.join(entry) if entry else 'epsilon'
                else:
                    cell = "-"
                row += f" {cell:<15}"
            lines.append(row)

        if self.conflicts:
            lines.append("\n!!! CONFLICTS DETECTED !!!")
            for c in self.conflicts:
                lines.append(f"  {c}")

        return '\n'.join(lines)


def compute_and_display():
    """Compute and display FIRST, FOLLOW sets and LL(1) table."""
    ff = FirstFollow()
    first, follow = ff.compute_all()

    print(ff.format_sets())

    ll1 = LL1Table(first_follow=ff)
    table = ll1.build()
    print("\n" + ll1.format_table())

    is_ll1, conflicts = ff.is_ll1()
    print(f"\nGrammar is LL(1): {is_ll1}")
    if conflicts:
        print("Conflicts:")
        for c in conflicts:
            print(f"  {c}")

    return ff, ll1


if __name__ == "__main__":
    compute_and_display()
