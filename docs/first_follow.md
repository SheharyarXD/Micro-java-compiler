============================================================
FIRST AND FOLLOW SETS
============================================================

--- FIRST SETS ---
FIRST(ActPars) = { ( }
FIRST(ActParsRest) = { ,, epsilon }
FIRST(Addop) = { +, - }
FIRST(Block) = { { }
FIRST(ClassDecl) = { class }
FIRST(Condition) = { (, -, char_const, ident, new, number }
FIRST(ConstDecl) = { final }
FIRST(ConstValue) = { char_const, number }
FIRST(Decl) = { class, final, ident }
FIRST(DeclList) = { class, epsilon, final, ident }
FIRST(Designator) = { ident }
FIRST(DesignatorRest) = { ., [, epsilon }
FIRST(DesignatorStmt) = { (, = }
FIRST(Expr) = { (, -, char_const, ident, new, number }
FIRST(ExprRest) = { +, -, epsilon }
FIRST(Factor) = { (, char_const, ident, new, number }
FIRST(FormPars) = { ident }
FIRST(FormParsRest) = { ,, epsilon }
FIRST(IdentList) = { ,, epsilon }
FIRST(MethodDecl) = { ident, void }
FIRST(MethodDeclList) = { epsilon, ident, void }
FIRST(MethodType) = { ident, void }
FIRST(Mulop) = { %, *, / }
FIRST(OptActParsInFactor) = { (, epsilon }
FIRST(OptActParsList) = { (, -, char_const, epsilon, ident, new, number }
FIRST(OptArray) = { [, epsilon }
FIRST(OptElse) = { else, epsilon }
FIRST(OptExpr) = { (, -, char_const, epsilon, ident, new, number }
FIRST(OptFormPars) = { epsilon, ident }
FIRST(OptNewArray) = { [, epsilon }
FIRST(OptWidth) = { ,, epsilon }
FIRST(Program) = { program }
FIRST(Relop) = { !=, <, <=, ==, >, >= }
FIRST(Selector) = { ., [ }
FIRST(Statement) = { ;, ident, if, print, read, return, while, { }
FIRST(StatementList) = { ;, epsilon, ident, if, print, read, return, while, { }
FIRST(Term) = { (, char_const, ident, new, number }
FIRST(TermRest) = { %, *, /, epsilon }
FIRST(Type) = { ident }
FIRST(VarDecl) = { ident }
FIRST(VarDeclList) = { epsilon, ident }

--- FOLLOW SETS ---
FOLLOW(ActPars) = { !=, %, ), *, +, ,, -, /, ;, <, <=, ==, >, >=, ] }
FOLLOW(ActParsRest) = { ) }
FOLLOW(Addop) = { (, char_const, ident, new, number }
FOLLOW(Block) = { ;, else, ident, if, print, read, return, void, while, {, } }
FOLLOW(ClassDecl) = { class, final, ident, { }
FOLLOW(Condition) = { ) }
FOLLOW(ConstDecl) = { class, final, ident, { }
FOLLOW(ConstValue) = { ; }
FOLLOW(Decl) = { class, final, ident, { }
FOLLOW(DeclList) = { { }
FOLLOW(Designator) = { !=, %, (, ), *, +, ,, -, /, ;, <, <=, =, ==, >, >=, ] }
FOLLOW(DesignatorRest) = { !=, %, (, ), *, +, ,, -, /, ;, <, <=, =, ==, >, >=, ] }
FOLLOW(DesignatorStmt) = { ;, else, ident, if, print, read, return, while, {, } }
FOLLOW(Expr) = { !=, ), ,, ;, <, <=, ==, >, >=, ] }
FOLLOW(ExprRest) = { !=, ), ,, ;, <, <=, ==, >, >=, ] }
FOLLOW(Factor) = { !=, %, ), *, +, ,, -, /, ;, <, <=, ==, >, >=, ] }
FOLLOW(FormPars) = { ) }
FOLLOW(FormParsRest) = { ) }
FOLLOW(IdentList) = { ; }
FOLLOW(MethodDecl) = { ident, void, } }
FOLLOW(MethodDeclList) = { } }
FOLLOW(MethodType) = { ident }
FOLLOW(Mulop) = { (, char_const, ident, new, number }
FOLLOW(OptActParsInFactor) = { !=, %, ), *, +, ,, -, /, ;, <, <=, ==, >, >=, ] }
FOLLOW(OptActParsList) = { ) }
FOLLOW(OptArray) = { ident }
FOLLOW(OptElse) = { ;, else, ident, if, print, read, return, while, {, } }
FOLLOW(OptExpr) = { ; }
FOLLOW(OptFormPars) = { ) }
FOLLOW(OptNewArray) = { !=, %, ), *, +, ,, -, /, ;, <, <=, ==, >, >=, ] }
FOLLOW(OptWidth) = { ) }
FOLLOW(Program) = { eof }
FOLLOW(Relop) = { (, -, char_const, ident, new, number }
FOLLOW(Selector) = { !=, %, (, ), *, +, ,, -, ., /, ;, <, <=, =, ==, >, >=, [, ] }
FOLLOW(Statement) = { ;, else, ident, if, print, read, return, while, {, } }
FOLLOW(StatementList) = { } }
FOLLOW(Term) = { !=, ), +, ,, -, ;, <, <=, ==, >, >=, ] }
FOLLOW(TermRest) = { !=, ), +, ,, -, ;, <, <=, ==, >, >=, ] }
FOLLOW(Type) = { ident }
FOLLOW(VarDecl) = { class, final, ident, {, } }
FOLLOW(VarDeclList) = { {, } }