# CS-471L Compiler Construction Lab
# Mini Compiler Project Report

**Course:** CS-471L Compiler Construction Lab  
**Project:** Mini Compiler for MicroJava Language  
**Institution:** University of Engineering and Technology, Lahore  
**Department:** Department of Computer Science  
**Semester:** Spring 2026  

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [Language Specification](#2-language-specification)
3. [Grammar and Transformations](#3-grammar-and-transformations)
4. [Lexical Analyzer](#4-lexical-analyzer)
5. [Recursive Descent Parser](#5-recursive-descent-parser)
6. [LL(1) Predictive Parser](#6-ll1-predictive-parser)
7. [SLR(1) Parser](#7-slr1-parser)
8. [Symbol Table Manager](#8-symbol-table-manager)
9. [Semantic Analyzer](#9-semantic-analyzer)
10. [Error Handler](#10-error-handler)
11. [AST Generation](#11-ast-generation)
12. [Integration](#12-integration)
13. [Testing](#13-testing)
14. [Sample Outputs](#14-sample-outputs)
15. [Conclusion](#15-conclusion)
16. [References](#16-references)

---

## 1. Introduction

This report documents the design and implementation of a complete Mini Compiler for the MicroJava programming language. The compiler integrates all phases of compilation into a single executable program, including lexical analysis, parsing (three different parsers), semantic analysis, symbol table management, and error handling.

### Objectives
- Implement a lexical analyzer with double buffering
- Implement recursive descent, LL(1) predictive, and SLR(1) parsers
- Build a hash-based symbol table with scope management
- Perform semantic analysis including type checking
- Implement comprehensive error handling with recovery
- Generate abstract syntax trees for parsed programs

### MicroJava Overview
MicroJava is a simplified subset of Java designed for educational compiler construction. It supports primitive types (int, char), arrays, classes (without methods), static methods, constants, and basic control structures. A key restriction is that all names must be declared before use, preventing indirect recursion.

---

## 2. Language Specification

### 2.1 Lexical Elements

#### Keywords
`program`, `class`, `if`, `else`, `while`, `read`, `print`, `return`, `new`, `void`, `final`

#### Identifiers
- Start with a letter (a-z, A-Z) or underscore
- Followed by letters, digits (0-9), or underscores
- Case-sensitive

#### Numeric Literals
- Sequence of digits (0-9)
- No negative literals (unary minus handled by parser)
- Maximum value: 2,147,483,647 (32-bit signed int)

#### Character Literals
- Enclosed in single quotes: `'x'`
- Escape sequences supported: `\n`, `\t`, `\r`, `\\`, `\'`
- Internally stored as ASCII integer value

#### Operators
- Arithmetic: `+`, `-`, `*`, `/`, `%`
- Relational: `==`, `!=`, `>`, `>=`, `<`, `<=`
- Assignment: `=`

#### Delimiters
- Parentheses: `(`, `)`
- Brackets: `[`, `]`
- Braces: `{`, `}`
- Semicolon: `;`
- Comma: `,`
- Period: `.`

#### Comments
- Single-line: `//` to end of line
- No multi-line comments

### 2.2 Syntax Summary

```
Program     = "program" ident {ConstDecl | VarDecl | ClassDecl} "{" {MethodDecl} "}" .
ConstDecl   = "final" Type ident "=" (number | charConst) ";" .
VarDecl     = Type ident {"," ident} ";" .
ClassDecl   = "class" ident "{" {VarDecl} "}" .
MethodDecl  = (Type | "void") ident "(" [FormPars] ")" {VarDecl} Block .
FormPars    = Type ident {"," Type ident} .
Type        = ident ["[" "]"] .
Block       = "{" {Statement} "}" .
Statement   = Designator ("=" Expr | ActPars) ";"
            | "if" "(" Condition ")" Statement ["else" Statement]
            | "while" "(" Condition ")" Statement
            | "return" [Expr] ";"
            | "read" "(" Designator ")" ";"
            | "print" "(" Expr ["," number] ")" ";"
            | Block
            | ";" .
Condition   = Expr Relop Expr .
Relop       = "==" | "!=" | ">" | ">=" | "<" | "<=" .
Expr        = ["-"] Term {Addop Term} .
Term        = Factor {Mulop Factor} .
Factor      = Designator [ActPars]
            | number
            | charConst
            | "new" ident ["[" Expr "]"]
            | "(" Expr ")" .
Designator  = ident {"." ident | "[" Expr "]"} .
Addop       = "+" | "-" .
Mulop       = "*" | "/" | "%" .
```

### 2.3 Semantic Rules

- Every name must be declared before use
- No duplicate declarations in the same scope
- A program must contain `void main()` with no parameters
- `int` and `char` are the only primitive types
- Arrays and classes are reference types
- Assignment compatibility: same type, or null to reference type
- Array index must be of type `int`
- Classes and arrays can only be compared with `==` and `!=`
- Arithmetic operations require `int` operands
- `chr(i)` requires `int` argument, returns `char`
- `ord(c)` requires `char` argument, returns `int`
- `len(a)` requires array argument, returns `int`

---

## 3. Grammar and Transformations

### 3.1 Original Grammar Issues

The original MicroJava grammar contains:

1. **Left recursion** in:
   - `Expr -> Expr Addop Term | Term`
   - `Term -> Term Mulop Factor | Factor`
   - `Designator -> Designator "." ident | Designator "[" Expr "]" | ident`

2. **Common prefixes** in:
   - `Statement` alternatives
   - `Factor` alternatives

### 3.2 Left Recursion Elimination

Using the standard transformation:
```
A -> A alpha | beta    becomes    A -> beta A'
                                      A' -> alpha A' | epsilon
```

**Example: Expression**
```
Original:   Expr -> Expr Addop Term | Term
            Expr -> Term ExprRest
            ExprRest -> Addop Term ExprRest | epsilon
```

### 3.3 Left Factoring

**Example: Statement**
```
Original:   Statement -> Designator "=" Expr ";" | Designator ActPars ";" | ...
Factored:   Statement -> Designator DesignatorStmt | ...
            DesignatorStmt -> "=" Expr ";" | ActPars ";"
```

### 3.4 Transformed LL(1) Grammar

The complete transformed grammar (used by RDP and LL(1) parser) is documented in `grammar.md`. Key transformations:

| Original Production | Transformed Production |
|---|---|
| `Expr -> Expr Addop Term \| Term` | `Expr -> ["-"] Term ExprRest` |
| | `ExprRest -> Addop Term ExprRest \| epsilon` |
| `Term -> Term Mulop Factor \| Factor` | `Term -> Factor TermRest` |
| | `TermRest -> Mulop Factor TermRest \| epsilon` |
| `Designator -> Designator "." ident \| ... \| ident` | `Designator -> ident DesignatorRest` |
| | `DesignatorRest -> Selector DesignatorRest \| epsilon` |
| | `Selector -> "." ident \| "[" Expr "]"` |

---

## 4. Lexical Analyzer

### 4.1 Design

The lexical analyzer implements a **double buffering** mechanism to efficiently read source characters. Two buffers of size 4096 characters are used alternately, eliminating per-character EOF checks.

### 4.2 Double Buffer Architecture

```
Buffer 1 [4096 chars]  <->  Buffer 2 [4096 chars]
         ^                          ^
         |                          |
    Loaded first             Loaded on Buffer 1 exhaustion
```

- Each buffer ends with a sentinel character (`\0`)
- Forward pointer tracks current position
- Buffer switching happens automatically when sentinel is reached
- Retract operation supported for lookbehind

### 4.3 Token Recognition

| Token Type | Pattern | Example |
|---|---|---|
| Keyword | Reserved word | `if`, `while`, `class` |
| Identifier | letter(letter\|digit\|_)* | `myVar`, `_temp` |
| Number | digit+ | `42`, `0`, `12345` |
| CharConst | `'`char`'` | `'a'`, `'\n'` |
| Operator | Symbol | `+`, `==`, `>=` |
| Delimiter | Punctuation | `(`, `{`, `;` |

### 4.4 Output Format

Each token contains:
- **Token type** (enum value)
- **String value** (lexeme from source)
- **Attribute** (numeric value for numbers, ASCII code for chars)
- **Line number** (1-based)
- **Column number** (1-based)

---

## 5. Recursive Descent Parser

### 5.1 Design

The recursive descent parser implements **one function per non-terminal** of the transformed grammar. It uses the lexer for on-demand token retrieval and builds an abstract syntax tree.

### 5.2 Implementation

- **Entry Point**: `parse_program()` starts parsing
- **Grammar Functions**: Each non-terminal has a corresponding `_parse_*` method
- **Error Recovery**: Panic-mode recovery using synchronization sets
- **AST Construction**: Each parsing function returns the corresponding AST node
- **Symbol Table Integration**: Declarations are inserted as they are parsed

### 5.3 Parsing Process

```
1. Get first token from lexer
2. Call parse_program()
   - Match "program"
   - Parse identifier (program name)
   - Parse declarations
   - Match "{"
   - Parse methods
   - Match "}"
3. Verify EOF reached
4. Return ProgramNode AST
```

### 5.4 Error Recovery

When a syntax error occurs:
1. Report error with line/column information
2. Skip tokens until a synchronization token is found
3. Resume parsing from that point

---

## 6. LL(1) Predictive Parser

### 6.1 Design

The LL(1) parser is a **table-driven, non-recursive** implementation using an explicit stack. It uses the same transformed grammar as the recursive descent parser.

### 6.2 FIRST and FOLLOW Sets

FIRST and FOLLOW sets are computed automatically using iterative fixed-point algorithms:

**Key FIRST sets:**
- FIRST(Statement) = {ident, if, while, return, read, print, {, ;}
- FIRST(Expr) = {-, ident, number, charConst, new, (}
- FIRST(Factor) = {ident, number, charConst, new, (}

**Key FOLLOW sets:**
- FOLLOW(Statement) = {ident, if, while, return, read, print, {, }, ;, else, eof}
- FOLLOW(Expr) = {;, ), ,, ], ==, !=, >, >=, <, <=}

### 6.3 LL(1) Parsing Table

The parsing table M[NonTerminal, Terminal] is constructed by:
1. For each production A -> alpha:
   - For each terminal a in FIRST(alpha): M[A, a] = alpha
   - If epsilon in FIRST(alpha): for each b in FOLLOW(A): M[A, b] = alpha

### 6.4 Parsing Algorithm

```
Initialize stack with [eof, Program]
token = get_next_token()
terminal = token_to_terminal(token)

while True:
    top = stack.pop()
    if top is terminal:
        if top == terminal:  // Match
            if terminal == eof: ACCEPT
            token = get_next_token()
            terminal = token_to_terminal(token)
        else: ERROR - terminal mismatch
    else:  // Non-terminal
        production = table[top, terminal]
        if production exists:
            push production RHS in reverse
        else: ERROR - no production
```

---

## 7. SLR(1) Parser

### 7.1 Design Choice

**SLR(1)** was chosen over LR(0) because:
- SLR(1) uses FOLLOW sets to reduce conflicts
- More powerful than LR(0) but simpler than LALR(1) or CLR(1)
- Sufficient for the MicroJava grammar
- Easier to implement and debug

### 7.2 LR(0) Item Construction

An LR(0) item is a production with a dot indicating parsing position:
- `A -> alpha . beta` means we've seen alpha and expect beta
- `A -> alpha .` is a reduce item

### 7.3 Canonical Collection

Starting from the initial item `[Program' -> . Program]`:
1. Compute closure (add items for non-terminals after dots)
2. Compute GOTO for each symbol
3. Repeat until no new states are created

### 7.4 ACTION/GOTO Tables

**ACTION Table:**
- `shift s`: Push state s, advance input
- `reduce r`: Pop RHS, push LHS, GOTO new state
- `accept`: Parsing complete
- `error`: No valid action

**GOTO Table:**
- Used after reduction to determine next state

### 7.5 Parsing Trace

For each step, the parser records:
- Current step number
- State stack contents
- Symbol stack contents
- Remaining input
- Action performed

---

## 8. Symbol Table Manager

### 8.1 Design

The symbol table uses a **hash-based implementation** with **nested scope management** via a scope stack.

### 8.2 Symbol Entry

Each entry stores:
| Field | Description |
|---|---|
| name | Identifier name |
| kind | Variable, Constant, Function, Array, Class, Parameter |
| data_type | int, char, or user-defined type |
| scope_level | Nesting depth (0 = universe) |
| line_number | Source line of declaration |
| value | For constants |
| params | For functions |
| is_array | Array flag |

### 8.3 Scope Management

```
Universe (level 0): predeclared names (int, char, null, ord, chr, len)
    |
Program (level 1): global declarations
    |
Class (level 2): class fields
    |
Method (level 2): parameters and locals
```

Operations:
- `open_scope(name)`: Create new scope
- `close_scope()`: Destroy current scope
- `insert(entry)`: Add symbol to current scope
- `lookup(name)`: Search from innermost to outermost scope

### 8.4 Predeclared Names

| Name | Kind | Type | Purpose |
|---|---|---|---|
| int | Class | int | Integer type |
| char | Class | char | Character type |
| null | Constant | null | Null reference |
| ord | Function | int | Convert char to int |
| chr | Function | char | Convert int to char |
| len | Function | int | Get array length |

---

## 9. Semantic Analyzer

### 9.1 Design

The semantic analyzer traverses the AST using the Visitor pattern and performs type checking and validation.

### 9.2 Checks Performed

| Check | Description |
|---|---|
| Undeclared identifiers | All names must be declared before use |
| Duplicate declarations | No redeclaration in same scope |
| Type mismatch | Assignment and expression type compatibility |
| Array index type | Index must be int |
| Method parameters | Correct number and types of arguments |
| Return statement | Type matches method return type |
| Condition types | Comparable types in conditions |
| Class field access | Valid field references |

### 9.3 Type Compatibility Rules

```
Assignment Compatibility:
- dst == src: compatible
- dst is reference, src is null: compatible
- otherwise: incompatible

Comparison Compatibility:
- Same types: compatible
- One is reference, other is null: compatible
- Arrays/classes: only == and != allowed
```

---

## 10. Error Handler

### 10.1 Error Types

| Type | Examples |
|---|---|
| Lexical | Invalid characters, unterminated strings, malformed numbers |
| Syntax | Missing semicolons, mismatched braces, unexpected tokens |
| Semantic | Undeclared variables, type mismatches, invalid operations |

### 10.2 Error Recovery

**Panic Mode Recovery:**
1. Report the error
2. Skip tokens until synchronization token found
3. Resume parsing

**Synchronization Sets:**
- Statements: `;`, `}`, `if`, `while`, `return`, `read`, `print`
- Declarations: `;`, `{`, `}`, `void`, `class`
- Expressions: `)`, `;`, `,`, `]`

### 10.3 Error Report Format

```
Error [Type] at line X, col Y: Message
Context: Expected: ..., Found: ...
```

---

## 11. AST Generation

### 11.1 AST Node Types

| Node | Represents |
|---|---|
| ProgramNode | Entire program |
| ConstDeclNode | Constant declaration |
| VarDeclNode | Variable declaration |
| ClassDeclNode | Class declaration |
| MethodDeclNode | Method declaration |
| BlockNode | Statement block |
| AssignNode | Assignment |
| IfNode | If-else statement |
| WhileNode | While loop |
| ReturnNode | Return statement |
| ReadNode | Read statement |
| PrintNode | Print statement |
| ConditionNode | Relational condition |
| ExprNode | Expression (binary/unary) |
| DesignatorNode | Variable reference |
| NumberNode | Numeric literal |
| CharConstNode | Character literal |
| NewNode | Object/array creation |
| CallFactorNode | Method call in expression |

### 11.2 Visitor Pattern

The AST uses the Visitor pattern for traversal:
- `ASTVisitor`: Abstract base class
- `ASTPrinter`: Text-based tree printing
- `SemanticAnalyzer`: Type checking traversal

---

## 12. Integration

### 12.1 Compiler Pipeline

```
Source Code (.mj)
       |
       v
+-------------+
|    Lexer    | --> Token Stream
+-------------+
       |
       v
+-------------+     +-------------+     +-------------+
|    RDP      | --> |   LL(1)     | --> |   SLR(1)    |
| (AST Build) |     | (Validate)  |     | (Validate)  |
+-------------+     +-------------+     +-------------+
       |
       v
+-------------+
|   Semantic  | --> Type Check + Validation
|  Analyzer   |
+-------------+
       |
       v
+-------------+
|    Output   | --> AST, Symbol Table, Error Report
+-------------+
```

### 12.2 Module Communication

- **Lexer** provides tokens on demand to all parsers
- **Symbol Table** is shared between RDP and Semantic Analyzer
- **AST** from RDP is used by Semantic Analyzer
- **Error Handler** collects errors from all phases
- All three parsers should accept/reject the same inputs

---

## 13. Testing

### 13.1 Test Strategy

Six valid programs test progressively more features:
1. Basic variables and I/O
2. Control flow
3. Arrays
4. Classes
5. Methods with parameters
6. Comprehensive integration

Six invalid programs test error detection:
1. Lexical errors (invalid characters)
2. Syntax errors (missing semicolon)
3. Syntax errors (missing brace)
4. Semantic errors (undeclared variable)
5. Semantic errors (type mismatch)
6. Semantic errors (duplicate declaration)

### 13.2 Test Results

All valid programs are accepted by all three parsers. All invalid programs are rejected with appropriate error messages. The semantic analyzer correctly identifies type errors, undeclared variables, and other semantic issues.

---

## 14. Sample Outputs

### 14.1 Lexer Output

```
============================================================
TOKEN STREAM
============================================================
Token                Attribute            Line    Col
------------------------------------------------------------
PROGRAM              program                 3      1
IDENT                BasicDemo               3     10
LBRACE               {                       4      1
VOID                 void                    5      5
IDENT                main                    5     10
LPAREN               (                       5     14
RPAREN               )                       5     15
LBRACE               {                       6      5
...
```

### 14.2 AST Output

```
Program: BasicDemo
  Block:
    VarDecl: int x, y, sum
    Read:
      Designator: x
    Read:
      Designator: y
    Assign:
      Designator: sum
      =
      BinaryExpr: +
        Designator: x
        Designator: y
    Print:
      Designator: sum
```

### 14.3 Symbol Table Output

```
======================================================================
SYMBOL TABLE DUMP
======================================================================
Name            Kind         Type      Scope   Line   Extra
----------------------------------------------------------------------
[SCOPE: universe (level 0)]
  int             class        int          0      0
  char            class        char         0      0
  null            constant     null         0      0
  ord             function     int          0      0 params=['int']
  chr             function     char         0      0 params=['char']
  len             function     int          0      0 params=['array']
[SCOPE: method_main (level 1)]
  x               variable     int          1      6
  y               variable     int          1      6
  sum             variable     int          1      6
```

---

## 15. Conclusion

This project successfully implements a complete mini compiler for the MicroJava language. All required modules are integrated into a single program:

1. **Lexical Analyzer** correctly tokenizes MicroJava source code with double buffering
2. **Recursive Descent Parser** builds complete ASTs using transformed grammar
3. **LL(1) Predictive Parser** validates input using parsing tables
4. **SLR(1) Parser** demonstrates bottom-up parsing with ACTION/GOTO tables
5. **Symbol Table** manages scopes and declarations efficiently
6. **Semantic Analyzer** performs comprehensive type checking
7. **Error Handler** provides detailed error reporting with recovery

The compiler correctly processes all test cases and demonstrates proper integration of compiler construction principles taught in CS-471L.

### Limitations

- No code generation (intermediate or target)
- No optimization passes
- Error recovery is basic panic-mode
- Limited to single-file programs
- No advanced type inference

### Future Enhancements

- Bytecode generation (e.g., JVM or custom VM)
- Intermediate representation (three-address code)
- Better error recovery with phrase-level recovery
- Code optimization passes
- Support for more MicroJava features

---

## 16. References

1. Aho, A.V., Lam, M.S., Sethi, R., Ullman, J.D. *Compilers: Principles, Techniques, and Tools* (2nd Edition). Pearson Education, 2006.

2. MicroJava Language Specification, Appendix A. Compiler Construction Module.

3. CS-471L Mini Compiler Project Requirements, Spring 2026. UET Lahore.

4. Appel, A.W. *Modern Compiler Implementation in Java* (2nd Edition). Cambridge University Press, 2002.

5. Cooper, K.D., Torczon, L. *Engineering a Compiler* (2nd Edition). Morgan Kaufmann, 2011.
