# MicroJava Grammar Specification

## Original MicroJava Grammar

### Program Structure
```
Program     = "program" ident {ConstDecl | VarDecl | ClassDecl} "{" {MethodDecl} "}" .
```

### Declarations
```
ConstDecl   = "final" Type ident "=" (number | charConst) ";" .
VarDecl     = Type ident {"," ident} ";" .
ClassDecl   = "class" ident "{" {VarDecl} "}" .
MethodDecl  = (Type | "void") ident "(" [FormPars] ")" {VarDecl} Block .
FormPars    = Type ident {"," Type ident} .
```

### Types
```
Type        = ident ["[" "]"] .
```

### Statements
```
Block       = "{" {Statement} "}" .
Statement   = Designator ("=" Expr | ActPars) ";"
            | "if" "(" Condition ")" Statement ["else" Statement]
            | "while" "(" Condition ")" Statement
            | "return" [Expr] ";"
            | "read" "(" Designator ")" ";"
            | "print" "(" Expr ["," number] ")" ";"
            | Block
            | ";" .
```

### Expressions
```
Condition   = Expr Relop Expr .
Expr        = ["-"] Term {Addop Term} .
Term        = Factor {Mulop Factor} .
Factor      = Designator [ActPars]
            | number
            | charConst
            | "new" ident ["[" Expr "]"]
            | "(" Expr ")" .
Designator  = ident {"." ident | "[" Expr "]"} .
```

### Operators
```
Addop       = "+" | "-" .
Mulop       = "*" | "/" | "%" .
Relop       = "==" | "!=" | ">" | ">=" | "<" | "<=" .
```

### Method Calls
```
ActPars     = "(" [Expr {"," Expr}] ")" .
```

## Transformed LL(1) Grammar

Left recursion has been eliminated and left factoring applied:

```
Program         -> "program" ident DeclList "{" MethodDeclList "}"
DeclList        -> Decl DeclList | epsilon
Decl            -> ConstDecl | VarDecl | ClassDecl
ConstDecl       -> "final" Type ident "=" ConstValue ";"
ConstValue      -> number | charConst
VarDecl         -> Type ident IdentList ";"
IdentList       -> "," ident IdentList | epsilon
ClassDecl       -> "class" ident "{" VarDeclList "}"
VarDeclList     -> VarDecl VarDeclList | epsilon
MethodDeclList  -> MethodDecl MethodDeclList | epsilon
MethodDecl      -> MethodType ident "(" OptFormPars ")" VarDeclList Block
MethodType      -> Type | "void"
OptFormPars     -> FormPars | epsilon
FormPars        -> Type ident FormParsRest
FormParsRest    -> "," Type ident FormParsRest | epsilon
Type            -> ident OptArray
OptArray        -> "[" "]" | epsilon
Block           -> "{" StatementList "}"
StatementList   -> Statement StatementList | epsilon
Statement       -> Designator DesignatorStmt
                | "if" "(" Condition ")" Statement OptElse
                | "while" "(" Condition ")" Statement
                | "return" OptExpr ";"
                | "read" "(" Designator ")" ";"
                | "print" "(" Expr OptWidth ")" ";"
                | Block
                | ";"
DesignatorStmt  -> "=" Expr ";" | ActPars ";"
OptElse         -> "else" Statement | epsilon
OptExpr         -> Expr | epsilon
OptWidth        -> "," number | epsilon
ActPars         -> "(" OptActParsList ")"
OptActParsList  -> Expr ActParsRest | epsilon
ActParsRest     -> "," Expr ActParsRest | epsilon
Condition       -> Expr Relop Expr
Relop           -> "==" | "!=" | ">" | ">=" | "<" | "<="
Expr            -> "-" Term ExprRest | Term ExprRest
ExprRest        -> Addop Term ExprRest | epsilon
Addop           -> "+" | "-"
Term            -> Factor TermRest
TermRest        -> Mulop Factor TermRest | epsilon
Mulop           -> "*" | "/" | "%"
Factor          -> Designator OptActParsInFactor
                | number
                | charConst
                | "new" ident OptNewArray
                | "(" Expr ")"
OptActParsInFactor  -> ActPars | epsilon
OptNewArray     -> "[" Expr "]" | epsilon
Designator      -> ident DesignatorRest
DesignatorRest  -> Selector DesignatorRest | epsilon
Selector        -> "." ident | "[" Expr "]"
```

## Augmented LR Grammar

```
Program'        -> Program
Program         -> "program" ident DeclList "{" MethodDeclList "}"
DeclList        -> Decl DeclList | epsilon
Decl            -> ConstDecl | VarDecl | ClassDecl
ConstDecl       -> "final" Type ident "=" ConstValue ";"
ConstValue      -> number | charConst
VarDecl         -> Type ident IdentList ";"
IdentList       -> "," ident IdentList | epsilon
ClassDecl       -> "class" ident "{" VarDeclList "}"
VarDeclList     -> VarDecl VarDeclList | epsilon
MethodDeclList  -> MethodDecl MethodDeclList | epsilon
MethodDecl      -> MethodType ident "(" OptFormPars ")" VarDeclList Block
MethodType      -> Type | "void"
OptFormPars     -> FormPars | epsilon
FormPars        -> Type ident FormParsRest
FormParsRest    -> "," Type ident FormParsRest | epsilon
Type            -> ident OptArray
OptArray        -> "[" "]" | epsilon
Block           -> "{" StatementList "}"
StatementList   -> Statement StatementList | epsilon
Statement       -> Designator DesignatorStmt
                | "if" "(" Condition ")" Statement OptElse
                | "while" "(" Condition ")" Statement
                | "return" OptExpr ";"
                | "read" "(" Designator ")" ";"
                | "print" "(" Expr OptWidth ")" ";"
                | Block
                | ";"
```

## Grammar Transformation Process

### 1. Left Recursion Elimination

The original grammar contains left recursion in:
- `Expr -> Expr Addop Term | Term`
- `Term -> Term Mulop Factor | Factor`
- `Designator -> Designator "." ident | Designator "[" Expr "]" | ident`

These were eliminated using standard techniques:
```
A -> A alpha | beta
becomes:
A -> beta A'
A' -> alpha A' | epsilon
```

### 2. Left Factoring

Applied to productions with common prefixes:
- `Statement` alternatives factored
- `Factor` alternatives with `Designator` prefix factored
- `Designator` field/array access factored

### 3. Result

The transformed grammar is suitable for:
- **Recursive Descent Parser**: No left recursion, LL-compatible
- **LL(1) Predictive Parser**: Properly left-factored
- **SLR(1) Parser**: Original grammar used (LR parsers handle left recursion naturally)

## First and Follow Sets

See `first_follow.md` for the complete computed FIRST and FOLLOW sets for all non-terminals.
