"""
Semantic Analyzer for MicroJava Compiler
Performs type checking, scope validation, and semantic analysis.
Traverses the AST and reports semantic errors.
"""

from typing import Optional, Dict, List, Set, Any
from ast_nodes import (
    ASTNode, ProgramNode, ConstDeclNode, VarDeclNode, ClassDeclNode,
    MethodDeclNode, ParamNode, BlockNode, AssignNode, CallNode,
    IfNode, WhileNode, ReturnNode, ReadNode, PrintNode, ConditionNode,
    ExprNode, TermNode, FactorNode, DesignatorNode, NumberNode,
    CharConstNode, NewNode, CallFactorNode, EmptyStmtNode,
    ASTVisitor
)
from symbol_table import SymbolTable, SymbolEntry, SymbolKind
from error_handler import ErrorHandler


class SemanticAnalyzer(ASTVisitor):
    """
    Semantic analyzer that traverses the AST and performs type checking.
    Manages its own symbol table with proper scope lifecycle.
    """

    def __init__(self, error_handler: ErrorHandler = None):
        self.error_handler = error_handler or ErrorHandler()
        self.symbol_table: SymbolTable = SymbolTable()
        self.current_method_return_type = None
        self.errors_found = 0

    def analyze(self, ast: ProgramNode) -> bool:
        """
        Analyze the AST for semantic errors.
        Returns True if no errors, False otherwise.
        """
        if ast is None:
            self.error_handler.semantic_error("No AST to analyze", 0, 0)
            return False

        # Reset symbol table
        self.symbol_table.reset()
        self.errors_found = 0

        ast.accept(self)
        return not self.error_handler.has_errors()

    def get_symbol_table(self) -> SymbolTable:
        """Get the populated symbol table."""
        return self.symbol_table

    def _check_type(self, expected: str, actual: str, node: ASTNode, msg: str = "") -> bool:
        """Check if actual type matches expected type."""
        if expected != actual and actual != "unknown" and actual != "":
            if not msg:
                msg = f"Type mismatch: expected '{expected}', got '{actual}'"
            self.error_handler.semantic_error(msg, node.line, node.column)
            self.errors_found += 1
            return False
        return True

    def _check_exists(self, name: str, node: ASTNode, kind: str = "identifier") -> Optional[SymbolEntry]:
        """Check if an identifier has been declared."""
        entry = self.symbol_table.lookup(name)
        if entry is None:
            self.error_handler.semantic_error(
                f"Undeclared {kind}: '{name}'",
                node.line, node.column
            )
            self.errors_found += 1
            return None
        return entry

    def _is_int(self, type_name: str) -> bool:
        """Check if type is int."""
        return type_name == "int"

    def _is_compatible(self, t1: str, t2: str) -> bool:
        """Check if two types are compatible."""
        if t1 == t2:
            return True
        if t1 == "null" or t2 == "null":
            return True
        if t1.endswith("[]") and t2.endswith("[]"):
            return t1 == t2
        return False

    def _is_assignment_compatible(self, dst: str, src: str) -> bool:
        """Check if src is assignment compatible with dst."""
        if dst == src:
            return True
        if src == "null" and (dst.endswith("[]") or self._is_class_type(dst)):
            return True
        return False

    def _is_class_type(self, type_name: str) -> bool:
        """Check if a type name refers to a user-defined class."""
        if type_name in ("int", "char"):
            return False
        entry = self.symbol_table.lookup(type_name)
        return entry is not None and entry.kind == SymbolKind.CLASS

    def _get_expr_type(self, node: ASTNode) -> str:
        """Infer the type of an expression node."""
        if isinstance(node, NumberNode):
            return "int"
        elif isinstance(node, CharConstNode):
            return "char"
        elif isinstance(node, DesignatorNode):
            entry = self.symbol_table.lookup(node.name)
            if entry:
                return entry.data_type
            return "unknown"
        elif isinstance(node, NewNode):
            if node.size_expr:
                return f"{node.new_type}[]"
            return node.new_type
        elif isinstance(node, CallFactorNode):
            entry = self.symbol_table.lookup(node.designator.name)
            if entry:
                return entry.data_type
            return "unknown"
        elif isinstance(node, ExprNode):
            if node.unary:
                return self._get_expr_type(node.left) if node.left else "unknown"
            if node.left and not node.right and not node.op:
                return self._get_expr_type(node.left)
            return self._get_expr_type(node.left) if node.left else "unknown"
        elif isinstance(node, TermNode):
            if node.left and not node.right and not node.op:
                return self._get_expr_type(node.left)
            return self._get_expr_type(node.left) if node.left else "unknown"
        return "unknown"

    def _insert_symbol(self, name: str, kind: SymbolKind, data_type: str,
                       line: int, **kwargs) -> bool:
        """Insert a symbol into the current scope."""
        if name == "unknown":
            return False
        if self.symbol_table.is_duplicate(name):
            self.error_handler.semantic_error(
                f"Duplicate declaration: '{name}'",
                line, 0
            )
            self.errors_found += 1
            return False

        entry = SymbolEntry(
            name=name, kind=kind, data_type=data_type,
            scope_level=self.symbol_table.get_scope_level(),
            line_number=line, **kwargs
        )
        return self.symbol_table.insert(entry)

    # ---- Visitor Methods ----

    def visit_program(self, node: ProgramNode):
        """Visit program node."""
        # Check for main method
        has_main = any(
            m.name == "main" and m.return_type == "void" and len(m.params) == 0
            for m in node.methods
        )
        if not has_main:
            self.error_handler.semantic_error(
                "Program must contain a void main() method with no parameters",
                node.line, node.column
            )

        # Close universe scope's program insertion and open program scope
        self.symbol_table.open_scope("program")

        for decl in node.declarations:
            decl.accept(self)
        for method in node.methods:
            method.accept(self)

        self.symbol_table.close_scope()

    def visit_const_decl(self, node: ConstDeclNode):
        """Visit constant declaration."""
        self._insert_symbol(
            node.name, SymbolKind.CONSTANT, node.const_type,
            node.line, value=node.value
        )

    def visit_var_decl(self, node: VarDeclNode):
        """Visit variable declaration."""
        # Check that type exists
        if node.var_type not in ("int", "char"):
            if not self._is_class_type(node.var_type) and node.var_type != "void":
                entry = self.symbol_table.lookup(node.var_type)
                if entry is None:
                    self.error_handler.semantic_error(
                        f"Unknown type: '{node.var_type}'",
                        node.line, node.column
                    )

        for name in node.names:
            kind = SymbolKind.ARRAY if node.is_array else SymbolKind.VARIABLE
            self._insert_symbol(name, kind, node.var_type, node.line, is_array=node.is_array)

    def visit_class_decl(self, node: ClassDeclNode):
        """Visit class declaration."""
        self._insert_symbol(node.name, SymbolKind.CLASS, node.name, node.line)

        self.symbol_table.open_scope(f"class_{node.name}")
        for field in node.fields:
            field.accept(self)
        self.symbol_table.close_scope()

    def visit_method_decl(self, node: MethodDeclNode):
        """Visit method declaration."""
        self.current_method_return_type = node.return_type

        # Insert method into parent scope
        self._insert_symbol(
            node.name, SymbolKind.FUNCTION, node.return_type,
            node.line, params=[p.param_type for p in node.params]
        )

        self.symbol_table.open_scope(f"method_{node.name}")

        # Parameters are in method scope
        for param in node.params:
            param.accept(self)

        # Local variables
        for local in node.locals:
            local.accept(self)

        if node.body:
            node.body.accept(self)

        self.symbol_table.close_scope()
        self.current_method_return_type = None

    def visit_param(self, node: ParamNode):
        """Visit parameter."""
        kind = SymbolKind.ARRAY if node.is_array else SymbolKind.PARAMETER
        self._insert_symbol(node.name, kind, node.param_type, node.line, is_array=node.is_array)

    def visit_block(self, node: BlockNode):
        """Visit block."""
        for stmt in node.statements:
            stmt.accept(self)

    def visit_assign(self, node: AssignNode):
        """Visit assignment. Check type compatibility."""
        lhs_entry = self.symbol_table.lookup(node.designator.name)
        if lhs_entry is None:
            self.error_handler.semantic_error(
                f"Undeclared variable: '{node.designator.name}'",
                node.line, node.column
            )
            return

        if lhs_entry.kind not in (SymbolKind.VARIABLE, SymbolKind.ARRAY,
                                    SymbolKind.FIELD, SymbolKind.PARAMETER):
            self.error_handler.semantic_error(
                f"Cannot assign to {lhs_entry.kind.value}: '{node.designator.name}'",
                node.line, node.column
            )

        rhs_type = self._get_expr_type(node.expr)
        if rhs_type == "unknown":
            node.expr.accept(self)
            rhs_type = self._get_expr_type(node.expr)

        if rhs_type != "unknown" and not self._is_assignment_compatible(lhs_entry.data_type, rhs_type):
            self.error_handler.semantic_error(
                f"Cannot assign '{rhs_type}' to '{lhs_entry.data_type}'",
                node.line, node.column
            )

        node.expr.accept(self)
        node.designator.accept(self)

    def visit_call(self, node: CallNode):
        """Visit method call statement."""
        entry = self._check_exists(node.designator.name, node, "method")
        if entry is None:
            return

        if entry.kind != SymbolKind.FUNCTION:
            self.error_handler.semantic_error(
                f"'{node.designator.name}' is not a method",
                node.line, node.column
            )
            return

        expected_params = len(entry.params) if entry.params else 0
        actual_params = len(node.args)
        if expected_params != actual_params:
            self.error_handler.semantic_error(
                f"Method '{node.designator.name}' expects {expected_params} "
                f"parameters, got {actual_params}",
                node.line, node.column
            )

        for arg in node.args:
            arg.accept(self)

    def visit_if(self, node: IfNode):
        """Visit if statement."""
        node.condition.accept(self)
        node.then_stmt.accept(self)
        if node.else_stmt:
            node.else_stmt.accept(self)

    def visit_while(self, node: WhileNode):
        """Visit while statement."""
        node.condition.accept(self)
        node.body.accept(self)

    def visit_return(self, node: ReturnNode):
        """Visit return statement."""
        if self.current_method_return_type == "void":
            if node.expr is not None:
                self.error_handler.semantic_error(
                    "Void method cannot return a value",
                    node.line, node.column
                )
        else:
            if node.expr is None:
                self.error_handler.semantic_error(
                    f"Method must return a value of type '{self.current_method_return_type}'",
                    node.line, node.column
                )
            else:
                expr_type = self._get_expr_type(node.expr)
                if not self._is_assignment_compatible(self.current_method_return_type, expr_type):
                    self.error_handler.semantic_error(
                        f"Return type mismatch: expected '{self.current_method_return_type}', "
                        f"got '{expr_type}'",
                        node.line, node.column
                    )

        if node.expr:
            node.expr.accept(self)

    def visit_read(self, node: ReadNode):
        """Visit read statement."""
        entry = self._check_exists(node.designator.name, node, "variable")
        if entry is None:
            return

        if entry.data_type not in ("int", "char"):
            self.error_handler.semantic_error(
                f"read() requires int or char variable, got '{entry.data_type}'",
                node.line, node.column
            )

    def visit_print(self, node: PrintNode):
        """Visit print statement."""
        expr_type = self._get_expr_type(node.expr)
        if expr_type not in ("int", "char", "unknown"):
            self.error_handler.semantic_error(
                f"print() requires int or char expression, got '{expr_type}'",
                node.line, node.column
            )
        node.expr.accept(self)

    def visit_condition(self, node: ConditionNode):
        """Visit condition."""
        left_type = self._get_expr_type(node.left)
        right_type = self._get_expr_type(node.right)

        if left_type != "unknown" and right_type != "unknown":
            if not self._is_compatible(left_type, right_type):
                self.error_handler.semantic_error(
                    f"Incompatible types in condition: '{left_type}' and '{right_type}'",
                    node.line, node.column
                )

            if left_type.endswith("[]") or self._is_class_type(left_type):
                if node.relop not in ('==', '!='):
                    self.error_handler.semantic_error(
                        f"Arrays and classes can only use == and !=, not {node.relop}",
                        node.line, node.column
                    )

        node.left.accept(self)
        node.right.accept(self)

    def visit_expr(self, node: ExprNode):
        """Visit expression."""
        if node.unary:
            operand_type = self._get_expr_type(node.left)
            if operand_type != "unknown" and operand_type != "int":
                self.error_handler.semantic_error(
                    f"Unary minus requires int, got '{operand_type}'",
                    node.line, node.column
                )
        elif node.op:
            left_type = self._get_expr_type(node.left)
            right_type = self._get_expr_type(node.right)
            if left_type != "unknown" and right_type != "unknown":
                if left_type != "int" or right_type != "int":
                    self.error_handler.semantic_error(
                        f"Arithmetic operation '{node.op}' requires int operands, "
                        f"got '{left_type}' and '{right_type}'",
                        node.line, node.column
                    )

        if node.left:
            node.left.accept(self)
        if node.right:
            node.right.accept(self)

    def visit_term(self, node: TermNode):
        """Visit term."""
        if node.op:
            left_type = self._get_expr_type(node.left)
            right_type = self._get_expr_type(node.right)
            if left_type != "unknown" and right_type != "unknown":
                if left_type != "int" or right_type != "int":
                    self.error_handler.semantic_error(
                        f"Arithmetic operation '{node.op}' requires int operands, "
                        f"got '{left_type}' and '{right_type}'",
                        node.line, node.column
                    )

        if node.left:
            node.left.accept(self)
        if node.right:
            node.right.accept(self)

    def visit_factor(self, node: FactorNode):
        """Visit factor."""
        if hasattr(node, 'accept') and node is not None:
            if isinstance(node, DesignatorNode):
                self.visit_designator(node)
            elif isinstance(node, NumberNode):
                self.visit_number(node)
            elif isinstance(node, CharConstNode):
                self.visit_char_const(node)
            elif isinstance(node, NewNode):
                self.visit_new(node)
            elif isinstance(node, CallFactorNode):
                self.visit_call_factor(node)

    def visit_designator(self, node: DesignatorNode):
        """Visit designator."""
        entry = self.symbol_table.lookup(node.name)
        if entry is None:
            self.error_handler.semantic_error(
                f"Undeclared identifier: '{node.name}'",
                node.line, node.column
            )
            return

        current_type = entry.data_type
        for selector in node.selectors:
            if isinstance(selector, str):
                class_entry = self.symbol_table.lookup(current_type)
                if class_entry is None or class_entry.kind != SymbolKind.CLASS:
                    self.error_handler.semantic_error(
                        f"Type '{current_type}' is not a class",
                        node.line, node.column
                    )
                    break
                current_type = "unknown"
            else:
                if not current_type.endswith("[]"):
                    self.error_handler.semantic_error(
                        f"Cannot index non-array type '{current_type}'",
                        node.line, node.column
                    )
                    break
                current_type = current_type[:-2]

    def visit_number(self, node: NumberNode):
        """Visit number literal."""
        pass

    def visit_char_const(self, node: CharConstNode):
        """Visit char constant."""
        pass

    def visit_new(self, node: NewNode):
        """Visit new expression."""
        type_entry = self.symbol_table.lookup(node.new_type)
        if type_entry is None and node.new_type not in ("int", "char"):
            self.error_handler.semantic_error(
                f"Unknown type in new: '{node.new_type}'",
                node.line, node.column
            )
            return

        if node.size_expr:
            size_type = self._get_expr_type(node.size_expr)
            if size_type != "unknown" and size_type != "int":
                self.error_handler.semantic_error(
                    f"Array size must be int, got '{size_type}'",
                    node.line, node.column
                )
            node.size_expr.accept(self)

    def visit_call_factor(self, node: CallFactorNode):
        """Visit call factor."""
        entry = self._check_exists(node.designator.name, node, "method")
        if entry is None:
            return

        if entry.kind != SymbolKind.FUNCTION:
            self.error_handler.semantic_error(
                f"'{node.designator.name}' is not a method",
                node.line, node.column
            )
            return

        expected = len(entry.params) if entry.params else 0
        actual = len(node.args)
        if expected != actual:
            self.error_handler.semantic_error(
                f"Method '{node.designator.name}' expects {expected} "
                f"parameters, got {actual}",
                node.line, node.column
            )

        for arg in node.args:
            arg.accept(self)

    def visit_empty_stmt(self, node: EmptyStmtNode):
        """Visit empty statement."""
        pass

    def get_report(self) -> str:
        """Get semantic analysis report."""
        if self.errors_found == 0 and not self.error_handler.has_errors():
            return "Semantic Analysis: No errors found."
        return f"Semantic Analysis: {self.errors_found} error(s) found."
