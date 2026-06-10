#!/usr/bin/env python3
"""
MicroJava Compiler - Main Entry Point
Usage: python main.py <source_file> [options]

Options:
    --lexer-only     Run only lexical analysis
    --rd-only        Run only recursive descent parser
    --ll-only        Run only LL(1) predictive parser
    --lr-only        Run only SLR(1) parser
    --semantics      Run semantic analysis
    --output-dir     Directory for output files (default: ../output)
    --no-verbose     Suppress detailed output
    --help           Show this help message
"""

import sys
import os
import argparse

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from compiler import MicroJavaCompiler


def print_banner():
    """Print welcome banner."""
    print("=" * 60)
    print("  MicroJava Compiler v1.0")
    print("  CS-471L Compiler Construction Lab")
    print("  University of Engineering and Technology, Lahore")
    print("=" * 60)


def create_argument_parser() -> argparse.ArgumentParser:
    """Create command line argument parser."""
    parser = argparse.ArgumentParser(
        description="MicroJava Compiler - Compiles MicroJava source files",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py program.mj           Compile a MicroJava program
  python main.py test.mj --lr-only    Run only the LR parser
  python main.py test.mj --no-verbose Compile with minimal output
        """
    )
    parser.add_argument('source_file', help='MicroJava source file to compile')
    parser.add_argument('--lexer-only', action='store_true',
                       help='Run only lexical analysis')
    parser.add_argument('--rd-only', action='store_true',
                       help='Run only recursive descent parser')
    parser.add_argument('--ll-only', action='store_true',
                       help='Run only LL(1) predictive parser')
    parser.add_argument('--lr-only', action='store_true',
                       help='Run only SLR(1) parser')
    parser.add_argument('--semantics', action='store_true',
                       help='Run semantic analysis (requires AST)')
    parser.add_argument('--output-dir', default='../output',
                       help='Directory for output files (default: ../output)')
    parser.add_argument('--no-verbose', action='store_true',
                       help='Suppress detailed output')
    parser.add_argument('--version', action='version', version='MicroJava Compiler 1.0')

    return parser


def main():
    """Main entry point."""
    print_banner()

    parser = create_argument_parser()
    args = parser.parse_args()

    if not os.path.exists(args.source_file):
        print(f"Error: File not found: {args.source_file}")
        sys.exit(1)

    verbose = not args.no_verbose
    compiler = MicroJavaCompiler(verbose=verbose)

    # Load source
    if not compiler.load_source(args.source_file):
        print("Failed to load source file.")
        sys.exit(1)

    # Run selected phases
    if args.lexer_only:
        compiler.run_lexical_analysis()
    elif args.rd_only:
        compiler.run_lexical_analysis()
        compiler.run_recursive_descent_parser()
    elif args.ll_only:
        compiler.run_lexical_analysis()
        compiler.run_predictive_parser()
    elif args.lr_only:
        compiler.run_lexical_analysis()
        compiler.run_lr_parser()
    elif args.semantics:
        compiler.run_lexical_analysis()
        compiler.run_recursive_descent_parser()
        if compiler.ast:
            compiler.run_semantic_analysis()
        else:
            print("Cannot run semantic analysis: parsing failed.")
    else:
        # Full compilation
        compiler.compile(args.source_file)

    # Generate outputs
    compiler.generate_outputs(args.output_dir)

    # Final error report
    print("\n" + compiler.error_handler.error_summary())

    # Exit code
    if compiler.error_handler.has_errors():
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    main()
