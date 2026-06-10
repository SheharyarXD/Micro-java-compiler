"""
Integrated MicroJava Compiler
Main controller that orchestrates all compiler phases:
1. Lexical Analysis
2. Parsing (Recursive Descent, Predictive, LR)
3. Semantic Analysis
4. Symbol Table Management
5. AST Generation
6. Error Handling
"""

import os
import sys
import json
from typing import Optional, List, Dict, Any

from token_types import Token
from lexer import Lexer
from ast_nodes import ProgramNode, print_ast
from symbol_table import SymbolTable
from error_handler import ErrorHandler
from recursive_descent_parser import RecursiveDescentParser
from predictive_parser import PredictiveParser
from lr_parser import LRParser
from semantic_analyzer import SemanticAnalyzer
from first_follow import FirstFollow, LL1Table
from grammar import LL1_GRAMMAR, AUGMENTED_GRAMMAR, format_grammar


class MicroJavaCompiler:
    """
    Complete MicroJava Compiler integrating all phases.
    """

    def __init__(self, verbose: bool = True):
        self.verbose = verbose
        self.error_handler = ErrorHandler()
        self.symbol_table = SymbolTable()
        self.lexer: Optional[Lexer] = None
        self.ast: Optional[ProgramNode] = None
        self.source_code: str = ""

        # Results
        self.tokens: List[Token] = []
        self.rd_parser: Optional[RecursiveDescentParser] = None
        self.ll_parser: Optional[PredictiveParser] = None
        self.lr_parser: Optional[LRParser] = None
        self.semantic: Optional[SemanticAnalyzer] = None

        # Output strings
        self.lexer_output = ""
        self.rd_output = ""
        self.ll_output = ""
        self.lr_output = ""
        self.semantic_output = ""
        self.symbol_table_output = ""

    def load_source(self, filepath: str) -> bool:
        """Load source code from file."""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                self.source_code = f.read()
            return True
        except Exception as e:
            print(f"Error loading file: {e}")
            return False

    def load_source_string(self, source: str):
        """Load source code from string."""
        self.source_code = source

    def run_lexical_analysis(self) -> bool:
        """Run lexical analysis phase."""
        if self.verbose:
            print("\n" + "=" * 60)
            print("PHASE 1: LEXICAL ANALYSIS")
            print("=" * 60)

        self.error_handler.reset()
        self.lexer = Lexer.from_string(self.source_code, self.error_handler)
        self.tokens = self.lexer.scan_all()
        self.lexer_output = self.lexer.print_token_stream()

        if self.verbose:
            print(self.lexer_output)
            if self.error_handler.has_errors():
                print(self.error_handler.error_summary())

        return not self.error_handler.has_errors()

    def run_recursive_descent_parser(self) -> bool:
        """Run recursive descent parser."""
        if self.verbose:
            print("\n" + "=" * 60)
            print("PHASE 2A: RECURSIVE DESCENT PARSER")
            print("=" * 60)

        self.error_handler.reset()
        self.symbol_table.reset()

        lexer = Lexer.from_string(self.source_code, self.error_handler)
        self.rd_parser = RecursiveDescentParser(
            lexer, self.error_handler, self.symbol_table
        )
        self.ast = self.rd_parser.parse()

        if self.ast and self.verbose:
            print("\n--- Abstract Syntax Tree ---")
            print(print_ast(self.ast))
            print("\n--- Parse Trace (first 20 lines) ---")
            trace_lines = self.rd_parser.get_trace().split('\n')[:20]
            print('\n'.join(trace_lines))

        success = self.ast is not None and not self.error_handler.has_errors()
        if self.verbose:
            print(f"\nRecursive Descent Parser: {'ACCEPT' if success else 'REJECT'}")
            if self.error_handler.has_errors():
                print(self.error_handler.error_summary())

        return success

    def run_predictive_parser(self) -> bool:
        """Run LL(1) predictive parser."""
        if self.verbose:
            print("\n" + "=" * 60)
            print("PHASE 2B: LL(1) PREDICTIVE PARSER")
            print("=" * 60)

        self.error_handler.reset()

        lexer = Lexer.from_string(self.source_code, self.error_handler)
        self.ll_parser = PredictiveParser(lexer, self.error_handler)
        accepted = self.ll_parser.parse()

        if self.verbose:
            print("\n--- FIRST and FOLLOW Sets ---")
            print(self.ll_parser.get_first_follow())
            print("\n--- LL(1) Parsing Table ---")
            print(self.ll_parser.get_parsing_table())
            print(f"\nLL(1) Predictive Parser: {'ACCEPT' if accepted else 'REJECT'}")
            if self.error_handler.has_errors():
                print(self.error_handler.error_summary())

        return accepted

    def run_lr_parser(self) -> bool:
        """Run SLR(1) parser."""
        if self.verbose:
            print("\n" + "=" * 60)
            print("PHASE 2C: SLR(1) PARSER")
            print("=" * 60)

        self.error_handler.reset()

        lexer = Lexer.from_string(self.source_code, self.error_handler)
        self.lr_parser = LRParser(self.error_handler)
        accepted = self.lr_parser.parse(lexer)

        if self.verbose:
            print("\n--- Canonical Collection ---")
            print(self.lr_parser.format_canonical_collection())
            print("\n--- ACTION and GOTO Tables ---")
            print(self.lr_parser.format_tables())
            print("\n--- Parsing Trace ---")
            print(self.lr_parser.get_trace())
            print(f"\nSLR(1) Parser: {'ACCEPT' if accepted else 'REJECT'}")
            if self.error_handler.has_errors():
                print(self.error_handler.error_summary())

        return accepted

    def run_semantic_analysis(self) -> bool:
        """Run semantic analysis on the AST."""
        if self.verbose:
            print("\n" + "=" * 60)
            print("PHASE 3: SEMANTIC ANALYSIS")
            print("=" * 60)

        if self.ast is None:
            print("No AST available. Run parser first.")
            return False

        self.error_handler.reset()
        self.semantic = SemanticAnalyzer(self.error_handler)
        success = self.semantic.analyze(self.ast)
        self.symbol_table = self.semantic.get_symbol_table()

        if self.verbose:
            print(self.semantic.get_report())
            print("\n--- Symbol Table ---")
            print(self.symbol_table.dump())
            if self.error_handler.has_errors():
                print(self.error_handler.error_summary())

        return success

    def compile(self, filepath: str) -> bool:
        """
        Run complete compilation pipeline.
        Returns True if compilation succeeds.
        """
        if not self.load_source(filepath):
            return False

        print(f"\nCompiling: {filepath}")
        print("=" * 60)

        # Phase 1: Lexical Analysis
        if not self.run_lexical_analysis():
            print("\nCompilation failed at Lexical Analysis phase.")
            return False

        # Phase 2A: Recursive Descent Parser + AST
        rd_ok = self.run_recursive_descent_parser()

        # Phase 2B: LL(1) Predictive Parser
        ll_ok = self.run_predictive_parser()

        # Phase 2C: SLR(1) Parser
        lr_ok = self.run_lr_parser()

        # Phase 3: Semantic Analysis
        sem_ok = False
        if self.ast:
            sem_ok = self.run_semantic_analysis()

        # Summary
        print("\n" + "=" * 60)
        print("COMPILATION SUMMARY")
        print("=" * 60)
        print(f"Lexical Analysis:    PASS")
        print(f"Recursive Descent:   {'PASS' if rd_ok else 'FAIL'}")
        print(f"LL(1) Parser:        {'PASS' if ll_ok else 'FAIL'}")
        print(f"SLR(1) Parser:       {'PASS' if lr_ok else 'FAIL'}")
        print(f"Semantic Analysis:   {'PASS' if sem_ok else 'FAIL/NOT RUN'}")

        all_pass = rd_ok and ll_ok and lr_ok
        if all_pass and self.verbose:
            print("\n*** ALL PARSERS ACCEPTED THE INPUT ***")

        return all_pass

    def generate_outputs(self, output_dir: str):
        """Generate output files for all phases."""
        os.makedirs(output_dir, exist_ok=True)

        # Lexer output
        if self.lexer_output:
            with open(os.path.join(output_dir, "lexer_output.txt"), 'w') as f:
                f.write(self.lexer_output)

        # AST output
        if self.ast:
            with open(os.path.join(output_dir, "ast_output.txt"), 'w') as f:
                f.write("ABSTRACT SYNTAX TREE\n")
                f.write("=" * 60 + "\n")
                f.write(print_ast(self.ast))
                f.write("\n\n")
                f.write("JSON REPRESENTATION\n")
                f.write("=" * 60 + "\n")
                try:
                    f.write(json.dumps(self.ast.to_dict(), indent=2))
                except (TypeError, ValueError) as e:
                    f.write(f"[JSON serialization note: {e}]\n")
                    f.write("Text representation above is complete.")

        # Symbol table output
        with open(os.path.join(output_dir, "symbol_table.txt"), 'w') as f:
            f.write(self.symbol_table.dump())

        # FIRST/FOLLOW and LL(1) table
        if self.ll_parser:
            with open(os.path.join(output_dir, "first_follow.txt"), 'w') as f:
                f.write(self.ll_parser.get_first_follow())
            with open(os.path.join(output_dir, "ll1_table.txt"), 'w') as f:
                f.write(self.ll_parser.get_parsing_table())

        # LR tables
        if self.lr_parser:
            with open(os.path.join(output_dir, "lr_tables.txt"), 'w') as f:
                f.write(self.lr_parser.format_tables())
            with open(os.path.join(output_dir, "lr_trace.txt"), 'w') as f:
                f.write(self.lr_parser.get_trace())

        # Error report
        with open(os.path.join(output_dir, "error_report.txt"), 'w') as f:
            f.write(self.error_handler.report())

        # Grammar files
        with open(os.path.join(output_dir, "ll1_grammar.txt"), 'w') as f:
            f.write("LL(1) GRAMMAR (Left-recursion eliminated)\n")
            f.write("=" * 60 + "\n")
            f.write(format_grammar(LL1_GRAMMAR))

        with open(os.path.join(output_dir, "lr_grammar.txt"), 'w') as f:
            f.write("LR GRAMMAR (Augmented)\n")
            f.write("=" * 60 + "\n")
            f.write(format_grammar(AUGMENTED_GRAMMAR))

        print(f"\nOutputs written to: {output_dir}")
