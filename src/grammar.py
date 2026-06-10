"""
Grammar Definitions for MicroJava Compiler
Contains both original and transformed grammars for all parser types.
"""

from typing import Dict, List, Set, Tuple, Optional


# Terminal symbols (token type names)
TERMINALS = {
    'program', 'class', 'if', 'else', 'while', 'read', 'print', 'return',
    'new', 'void', 'final', 'ident', 'number', 'char_const',
    '+', '-', '*', '/', '%', '==', '!=', '>', '>=', '<', '<=',
    '=', '(', ')', '[', ']', '{', '}', ';', ',', '.', 'eof'
}

# Non-terminal symbols
NON_TERMINALS = {
    'Program', 'DeclList', 'Decl', 'ConstDecl', 'VarDecl', 'ClassDecl',
    'MethodDeclList', 'MethodDecl', 'FormPars', 'FormParsRest',
    'Type', 'OptArray', 'Block', 'StatementList', 'Statement',
    'DesignatorStmt', 'ActPars', 'ActParsRest', 'Condition',
    'Expr', 'ExprRest', 'Term', 'TermRest', 'Factor',
    'Designator', 'DesignatorRest', 'Selector', 'Addop', 'Mulop', 'Relop',
    'VarDeclList', 'VarDeclStmt', 'IdentList',
    # Additional non-terminals in augmented grammar
    "Program'", 'MethodType', 'ConstValue', 'OptFormPars', 'OptActParsList',
    'OptActParsInFactor', 'OptArray', 'OptElse', 'OptExpr', 'OptNewArray',
    'OptWidth'
}

# Original MicroJava Grammar (left-recursive, for LR parser)
ORIGINAL_GRAMMAR: Dict[str, List[List[str]]] = {
    'Program': [
        ['program', 'ident', 'DeclList', '{', 'MethodDeclList', '}']
    ],
    'DeclList': [
        ['Decl', 'DeclList'],
        []
    ],
    'Decl': [
        ['ConstDecl'],
        ['VarDecl'],
        ['ClassDecl']
    ],
    'ConstDecl': [
        ['final', 'Type', 'ident', '=', 'ConstValue', ';']
    ],
    'ConstValue': [
        ['number'],
        ['char_const']
    ],
    'VarDecl': [
        ['Type', 'ident', 'IdentList', ';']
    ],
    'IdentList': [
        [',', 'ident', 'IdentList'],
        []
    ],
    'ClassDecl': [
        ['class', 'ident', '{', 'VarDeclList', '}']
    ],
    'VarDeclList': [
        ['VarDecl', 'VarDeclList'],
        []
    ],
    'MethodDeclList': [
        ['MethodDecl', 'MethodDeclList'],
        []
    ],
    'MethodDecl': [
        ['MethodType', 'ident', '(', 'OptFormPars', ')', 'VarDeclList', 'Block']
    ],
    'MethodType': [
        ['Type'],
        ['void']
    ],
    'OptFormPars': [
        ['FormPars'],
        []
    ],
    'FormPars': [
        ['Type', 'ident', 'FormParsRest']
    ],
    'FormParsRest': [
        [',', 'Type', 'ident', 'FormParsRest'],
        []
    ],
    'Type': [
        ['ident', 'OptArray']
    ],
    'OptArray': [
        ['[', ']'],
        []
    ],
    'Block': [
        ['{', 'StatementList', '}']
    ],
    'StatementList': [
        ['Statement', 'StatementList'],
        []
    ],
    'Statement': [
        ['Designator', 'DesignatorStmt'],
        ['if', '(', 'Condition', ')', 'Statement', 'OptElse'],
        ['while', '(', 'Condition', ')', 'Statement'],
        ['return', 'OptExpr', ';'],
        ['read', '(', 'Designator', ')', ';'],
        ['print', '(', 'Expr', 'OptWidth', ')', ';'],
        ['Block'],
        [';']
    ],
    'DesignatorStmt': [
        ['=', 'Expr', ';'],
        ['ActPars', ';']
    ],
    'OptElse': [
        ['else', 'Statement'],
        []
    ],
    'OptExpr': [
        ['Expr'],
        []
    ],
    'OptWidth': [
        [',', 'number'],
        []
    ],
    'ActPars': [
        ['(', 'OptActParsList', ')']
    ],
    'OptActParsList': [
        ['Expr', 'ActParsRest'],
        []
    ],
    'ActParsRest': [
        [',', 'Expr', 'ActParsRest'],
        []
    ],
    'Condition': [
        ['Expr', 'Relop', 'Expr']
    ],
    'Relop': [
        ['=='], ['!='], ['>'], ['>='], ['<'], ['<=']
    ],
    'Expr': [
        ['-', 'Term', 'ExprRest'],
        ['Term', 'ExprRest']
    ],
    'ExprRest': [
        ['Addop', 'Term', 'ExprRest'],
        []
    ],
    'Addop': [
        ['+'],
        ['-']
    ],
    'Term': [
        ['Factor', 'TermRest']
    ],
    'TermRest': [
        ['Mulop', 'Factor', 'TermRest'],
        []
    ],
    'Mulop': [
        ['*'],
        ['/'],
        ['%']
    ],
    'Factor': [
        ['Designator', 'OptActParsInFactor'],
        ['number'],
        ['char_const'],
        ['new', 'ident', 'OptNewArray'],
        ['(', 'Expr', ')']
    ],
    'OptActParsInFactor': [
        ['ActPars'],
        []
    ],
    'OptNewArray': [
        ['[', 'Expr', ']'],
        []
    ],
    'Designator': [
        ['ident', 'DesignatorRest']
    ],
    'DesignatorRest': [
        ['Selector', 'DesignatorRest'],
        []
    ],
    'Selector': [
        ['.', 'ident'],
        ['[', 'Expr', ']']
    ],
}

# Transformed Grammar - Left-recursion eliminated and left-factored (for LL parsers)
LL1_GRAMMAR: Dict[str, List[List[str]]] = {
    'Program': [
        ['program', 'ident', 'DeclList', '{', 'MethodDeclList', '}']
    ],
    'DeclList': [
        ['Decl', 'DeclList'],
        []
    ],
    'Decl': [
        ['ConstDecl'],
        ['VarDecl'],
        ['ClassDecl']
    ],
    'ConstDecl': [
        ['final', 'Type', 'ident', '=', 'ConstValue', ';']
    ],
    'ConstValue': [
        ['number'],
        ['char_const']
    ],
    'VarDecl': [
        ['Type', 'ident', 'IdentList', ';']
    ],
    'IdentList': [
        [',', 'ident', 'IdentList'],
        []
    ],
    'ClassDecl': [
        ['class', 'ident', '{', 'VarDeclList', '}']
    ],
    'VarDeclList': [
        ['VarDecl', 'VarDeclList'],
        []
    ],
    'MethodDeclList': [
        ['MethodDecl', 'MethodDeclList'],
        []
    ],
    'MethodDecl': [
        ['MethodType', 'ident', '(', 'OptFormPars', ')', 'VarDeclList', 'Block']
    ],
    'MethodType': [
        ['Type'],
        ['void']
    ],
    'OptFormPars': [
        ['FormPars'],
        []
    ],
    'FormPars': [
        ['Type', 'ident', 'FormParsRest']
    ],
    'FormParsRest': [
        [',', 'Type', 'ident', 'FormParsRest'],
        []
    ],
    'Type': [
        ['ident', 'OptArray']
    ],
    'OptArray': [
        ['[', ']'],
        []
    ],
    'Block': [
        ['{', 'StatementList', '}']
    ],
    'StatementList': [
        ['Statement', 'StatementList'],
        []
    ],
    'Statement': [
        ['Designator', 'DesignatorStmt'],
        ['if', '(', 'Condition', ')', 'Statement', 'OptElse'],
        ['while', '(', 'Condition', ')', 'Statement'],
        ['return', 'OptExpr', ';'],
        ['read', '(', 'Designator', ')', ';'],
        ['print', '(', 'Expr', 'OptWidth', ')', ';'],
        ['Block'],
        [';']
    ],
    'DesignatorStmt': [
        ['=', 'Expr', ';'],
        ['ActPars', ';']
    ],
    'OptElse': [
        ['else', 'Statement'],
        []
    ],
    'OptExpr': [
        ['Expr'],
        []
    ],
    'OptWidth': [
        [',', 'number'],
        []
    ],
    'ActPars': [
        ['(', 'OptActParsList', ')']
    ],
    'OptActParsList': [
        ['Expr', 'ActParsRest'],
        []
    ],
    'ActParsRest': [
        [',', 'Expr', 'ActParsRest'],
        []
    ],
    'Condition': [
        ['Expr', 'Relop', 'Expr']
    ],
    'Relop': [
        ['=='], ['!='], ['>'], ['>='], ['<'], ['<=']
    ],
    'Expr': [
        ['-', 'Term', 'ExprRest'],
        ['Term', 'ExprRest']
    ],
    'ExprRest': [
        ['Addop', 'Term', 'ExprRest'],
        []
    ],
    'Addop': [
        ['+'],
        ['-']
    ],
    'Term': [
        ['Factor', 'TermRest']
    ],
    'TermRest': [
        ['Mulop', 'Factor', 'TermRest'],
        []
    ],
    'Mulop': [
        ['*'],
        ['/'],
        ['%']
    ],
    'Factor': [
        ['Designator', 'OptActParsInFactor'],
        ['number'],
        ['char_const'],
        ['new', 'ident', 'OptNewArray'],
        ['(', 'Expr', ')']
    ],
    'OptActParsInFactor': [
        ['ActPars'],
        []
    ],
    'OptNewArray': [
        ['[', 'Expr', ']'],
        []
    ],
    'Designator': [
        ['ident', 'DesignatorRest']
    ],
    'DesignatorRest': [
        ['Selector', 'DesignatorRest'],
        []
    ],
    'Selector': [
        ['.', 'ident'],
        ['[', 'Expr', ']']
    ],
}

# Augmented grammar for LR parsing (with start symbol S')
AUGMENTED_START = "Program'"

AUGMENTED_GRAMMAR: Dict[str, List[List[str]]] = {
    AUGMENTED_START: [['Program']],
    **ORIGINAL_GRAMMAR
}

# All productions as a numbered list for LR parsing
ALL_PRODUCTIONS: List[Tuple[str, List[str]]] = []


def init_productions():
    """Initialize the numbered production list."""
    global ALL_PRODUCTIONS
    ALL_PRODUCTIONS = []
    for lhs, rhs_list in AUGMENTED_GRAMMAR.items():
        for rhs in rhs_list:
            ALL_PRODUCTIONS.append((lhs, rhs))


init_productions()


def get_production_number(lhs: str, rhs: List[str]) -> int:
    """Get the production number for a given production."""
    for i, (l, r) in enumerate(ALL_PRODUCTIONS):
        if l == lhs and r == rhs:
            return i
    return -1


def is_terminal(symbol: str) -> bool:
    """Check if a symbol is a terminal."""
    return symbol in TERMINALS or symbol == 'eof'


def is_non_terminal(symbol: str) -> bool:
    """Check if a symbol is a non-terminal."""
    return symbol in NON_TERMINALS or symbol == AUGMENTED_START


def get_rhs_first(rhs: List[str], first_sets: Dict[str, Set[str]]) -> Set[str]:
    """Compute FIRST set for a sequence of symbols."""
    result = set()
    all_can_be_empty = True

    for symbol in rhs:
        if is_terminal(symbol):
            result.add(symbol)
            all_can_be_empty = False
            break
        elif is_non_terminal(symbol):
            symbol_first = set(first_sets.get(symbol, set()))
            if '' in symbol_first:
                symbol_first.discard('')
                result.update(symbol_first)
            else:
                result.update(symbol_first)
                all_can_be_empty = False
                break

    if all_can_be_empty:
        result.add('')

    return result


def format_grammar(grammar: Dict[str, List[List[str]]]) -> str:
    """Format grammar as readable string."""
    lines = []
    for lhs, productions in grammar.items():
        rhs_strs = []
        for rhs in productions:
            if rhs:
                rhs_strs.append(' '.join(rhs))
            else:
                rhs_strs.append('epsilon')
        lines.append(f"{lhs} -> {' | '.join(rhs_strs)}")
    return '\n'.join(lines)
