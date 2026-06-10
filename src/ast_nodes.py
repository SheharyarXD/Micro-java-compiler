"""
Abstract Syntax Tree (AST) Node Classes for MicroJava Compiler
Defines all node types representing the structure of a MicroJava program.
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Any
from dataclasses import dataclass, field
from token_types import Token, TokenType


class ASTNode(ABC):
    """Base class for all AST nodes."""

    def __init__(self, line: int = 0, column: int = 0):
        self.line = line
        self.column = column

    @abstractmethod
    def accept(self, visitor):
        """Accept a visitor for traversal."""
        pass

    def to_dict(self) -> dict:
        """Convert node to dictionary representation."""
        return {"type": self.__class__.__name__}


class ProgramNode(ASTNode):
    """Root node representing a MicroJava program."""

    def __init__(self, name: str, declarations: List[ASTNode] = None,
                 methods: List[ASTNode] = None, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.name = name
        self.declarations = declarations or []
        self.methods = methods or []

    def accept(self, visitor):
        return visitor.visit_program(self)

    def to_dict(self) -> dict:
        return {
            "type": "Program",
            "name": self.name,
            "declarations": [d.to_dict() for d in self.declarations],
            "methods": [m.to_dict() for m in self.methods]
        }


class ConstDeclNode(ASTNode):
    """Constant declaration: final int x = 10;"""

    def __init__(self, const_type: str, name: str, value: Any,
                 line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.const_type = const_type
        self.name = name
        self.value = value

    def accept(self, visitor):
        return visitor.visit_const_decl(self)

    def to_dict(self) -> dict:
        return {
            "type": "ConstDecl",
            "const_type": self.const_type,
            "name": self.name,
            "value": self.value
        }


class VarDeclNode(ASTNode):
    """Variable declaration: int x, y, z;"""

    def __init__(self, var_type: str, names: List[str],
                 is_array: bool = False, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.var_type = var_type
        self.names = names
        self.is_array = is_array

    def accept(self, visitor):
        return visitor.visit_var_decl(self)

    def to_dict(self) -> dict:
        return {
            "type": "VarDecl",
            "var_type": self.var_type,
            "is_array": self.is_array,
            "names": self.names
        }


class ClassDeclNode(ASTNode):
    """Class declaration: class Name { ... }"""

    def __init__(self, name: str, fields: List['VarDeclNode'] = None,
                 line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.name = name
        self.fields = fields or []

    def accept(self, visitor):
        return visitor.visit_class_decl(self)

    def to_dict(self) -> dict:
        return {
            "type": "ClassDecl",
            "name": self.name,
            "fields": [f.to_dict() for f in self.fields]
        }


class MethodDeclNode(ASTNode):
    """Method declaration: void main() { ... }"""

    def __init__(self, return_type: str, name: str,
                 params: List['ParamNode'] = None,
                 locals: List['VarDeclNode'] = None,
                 body: 'BlockNode' = None,
                 line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.return_type = return_type
        self.name = name
        self.params = params or []
        self.locals = locals or []
        self.body = body

    def accept(self, visitor):
        return visitor.visit_method_decl(self)

    def to_dict(self) -> dict:
        return {
            "type": "MethodDecl",
            "return_type": self.return_type,
            "name": self.name,
            "params": [p.to_dict() for p in self.params],
            "locals": [l.to_dict() for l in self.locals],
            "body": self.body.to_dict() if self.body else None
        }


class ParamNode(ASTNode):
    """Formal parameter: int x"""

    def __init__(self, param_type: str, name: str,
                 is_array: bool = False, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.param_type = param_type
        self.name = name
        self.is_array = is_array

    def accept(self, visitor):
        return visitor.visit_param(self)

    def to_dict(self) -> dict:
        return {
            "type": "Param",
            "param_type": self.param_type,
            "name": self.name,
            "is_array": self.is_array
        }


class BlockNode(ASTNode):
    """Block statement: { statements... }"""

    def __init__(self, statements: List[ASTNode] = None,
                 line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.statements = statements or []

    def accept(self, visitor):
        return visitor.visit_block(self)

    def to_dict(self) -> dict:
        return {
            "type": "Block",
            "statements": [s.to_dict() for s in self.statements]
        }


class AssignNode(ASTNode):
    """Assignment statement: designator = expr;"""

    def __init__(self, designator: 'DesignatorNode', expr: ASTNode,
                 line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.designator = designator
        self.expr = expr

    def accept(self, visitor):
        return visitor.visit_assign(self)

    def to_dict(self) -> dict:
        return {
            "type": "Assign",
            "designator": self.designator.to_dict(),
            "expr": self.expr.to_dict()
        }


class CallNode(ASTNode):
    """Method call statement: designator(args);"""

    def __init__(self, designator: 'DesignatorNode',
                 args: List[ASTNode] = None,
                 line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.designator = designator
        self.args = args or []

    def accept(self, visitor):
        return visitor.visit_call(self)

    def to_dict(self) -> dict:
        return {
            "type": "Call",
            "designator": self.designator.to_dict(),
            "args": [a.to_dict() for a in self.args]
        }


class IfNode(ASTNode):
    """If statement: if (condition) stmt [else stmt]"""

    def __init__(self, condition: 'ConditionNode', then_stmt: ASTNode,
                 else_stmt: Optional[ASTNode] = None,
                 line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.condition = condition
        self.then_stmt = then_stmt
        self.else_stmt = else_stmt

    def accept(self, visitor):
        return visitor.visit_if(self)

    def to_dict(self) -> dict:
        return {
            "type": "If",
            "condition": self.condition.to_dict(),
            "then": self.then_stmt.to_dict(),
            "else": self.else_stmt.to_dict() if self.else_stmt else None
        }


class WhileNode(ASTNode):
    """While statement: while (condition) stmt"""

    def __init__(self, condition: 'ConditionNode', body: ASTNode,
                 line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.condition = condition
        self.body = body

    def accept(self, visitor):
        return visitor.visit_while(self)

    def to_dict(self) -> dict:
        return {
            "type": "While",
            "condition": self.condition.to_dict(),
            "body": self.body.to_dict()
        }


class ReturnNode(ASTNode):
    """Return statement: return [expr];"""

    def __init__(self, expr: Optional[ASTNode] = None,
                 line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.expr = expr

    def accept(self, visitor):
        return visitor.visit_return(self)

    def to_dict(self) -> dict:
        return {
            "type": "Return",
            "expr": self.expr.to_dict() if self.expr else None
        }


class ReadNode(ASTNode):
    """Read statement: read(designator);"""

    def __init__(self, designator: 'DesignatorNode',
                 line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.designator = designator

    def accept(self, visitor):
        return visitor.visit_read(self)

    def to_dict(self) -> dict:
        return {
            "type": "Read",
            "designator": self.designator.to_dict()
        }


class PrintNode(ASTNode):
    """Print statement: print(expr[, width]);"""

    def __init__(self, expr: ASTNode, width: Optional[int] = None,
                 line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.expr = expr
        self.width = width

    def accept(self, visitor):
        return visitor.visit_print(self)

    def to_dict(self) -> dict:
        return {
            "type": "Print",
            "expr": self.expr.to_dict(),
            "width": self.width
        }


class ConditionNode(ASTNode):
    """Condition: expr relop expr"""

    def __init__(self, left: ASTNode, relop: str, right: ASTNode,
                 line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.left = left
        self.relop = relop
        self.right = right

    def accept(self, visitor):
        return visitor.visit_condition(self)

    def to_dict(self) -> dict:
        return {
            "type": "Condition",
            "left": self.left.to_dict(),
            "relop": self.relop,
            "right": self.right.to_dict()
        }


class ExprNode(ASTNode):
    """Expression: handles unary minus and binary operations."""

    def __init__(self, op: Optional[str] = None, left: Optional[ASTNode] = None,
                 right: Optional[ASTNode] = None, unary: bool = False,
                 line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.op = op
        self.left = left
        self.right = right
        self.unary = unary

    def accept(self, visitor):
        return visitor.visit_expr(self)

    def to_dict(self) -> dict:
        if self.unary:
            return {
                "type": "UnaryExpr",
                "op": self.op,
                "operand": self.left.to_dict() if self.left else None
            }
        return {
            "type": "BinaryExpr",
            "op": self.op,
            "left": self.left.to_dict() if self.left else None,
            "right": self.right.to_dict() if self.right else None
        }


class TermNode(ASTNode):
    """Term: factor { (*|/|%) factor }"""

    def __init__(self, op: Optional[str] = None, left: Optional[ASTNode] = None,
                 right: Optional[ASTNode] = None,
                 line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.op = op
        self.left = left
        self.right = right

    def accept(self, visitor):
        return visitor.visit_term(self)

    def to_dict(self) -> dict:
        if self.op:
            return {
                "type": "Term",
                "op": self.op,
                "left": self.left.to_dict(),
                "right": self.right.to_dict()
            }
        return self.left.to_dict() if self.left else {"type": "Empty"}


class FactorNode(ASTNode):
    """Base class for factors."""

    def accept(self, visitor):
        return visitor.visit_factor(self)


class DesignatorNode(FactorNode):
    """Designator: ident { .ident | [expr] }"""

    def __init__(self, name: str, selectors: List[Any] = None,
                 line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.name = name
        self.selectors = selectors or []

    def accept(self, visitor):
        return visitor.visit_designator(self)

    def to_dict(self) -> dict:
        serializable_selectors = []
        for s in self.selectors:
            if isinstance(s, str):
                serializable_selectors.append(s)
            elif hasattr(s, 'to_dict'):
                serializable_selectors.append(s.to_dict())
            else:
                serializable_selectors.append(str(s))
        return {
            "type": "Designator",
            "name": self.name,
            "selectors": serializable_selectors
        }


class NumberNode(FactorNode):
    """Numeric literal."""

    def __init__(self, value: int, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.value = value

    def accept(self, visitor):
        return visitor.visit_number(self)

    def to_dict(self) -> dict:
        return {"type": "Number", "value": self.value}


class CharConstNode(FactorNode):
    """Character constant literal."""

    def __init__(self, value: int, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.value = value

    def accept(self, visitor):
        return visitor.visit_char_const(self)

    def to_dict(self) -> dict:
        return {"type": "CharConst", "value": self.value, "char": chr(self.value) if 32 <= self.value <= 126 else '?'}


class NewNode(FactorNode):
    """New expression: new Type [expr]"""

    def __init__(self, new_type: str, size_expr: Optional[ASTNode] = None,
                 line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.new_type = new_type
        self.size_expr = size_expr

    def accept(self, visitor):
        return visitor.visit_new(self)

    def to_dict(self) -> dict:
        return {
            "type": "New",
            "new_type": self.new_type,
            "size_expr": self.size_expr.to_dict() if self.size_expr else None
        }


class CallFactorNode(FactorNode):
    """Factor that is a method call: designator(args)"""

    def __init__(self, designator: DesignatorNode,
                 args: List[ASTNode] = None,
                 line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.designator = designator
        self.args = args or []

    def accept(self, visitor):
        return visitor.visit_call_factor(self)

    def to_dict(self) -> dict:
        return {
            "type": "CallFactor",
            "designator": self.designator.to_dict(),
            "args": [a.to_dict() for a in self.args]
        }


class EmptyStmtNode(ASTNode):
    """Empty statement: ;"""

    def accept(self, visitor):
        return visitor.visit_empty_stmt(self)

    def to_dict(self) -> dict:
        return {"type": "EmptyStmt"}


class ASTVisitor(ABC):
    """Abstract base class for AST visitors."""

    @abstractmethod
    def visit_program(self, node: ProgramNode):
        pass

    @abstractmethod
    def visit_const_decl(self, node: ConstDeclNode):
        pass

    @abstractmethod
    def visit_var_decl(self, node: VarDeclNode):
        pass

    @abstractmethod
    def visit_class_decl(self, node: ClassDeclNode):
        pass

    @abstractmethod
    def visit_method_decl(self, node: MethodDeclNode):
        pass

    @abstractmethod
    def visit_param(self, node: ParamNode):
        pass

    @abstractmethod
    def visit_block(self, node: BlockNode):
        pass

    @abstractmethod
    def visit_assign(self, node: AssignNode):
        pass

    @abstractmethod
    def visit_call(self, node: CallNode):
        pass

    @abstractmethod
    def visit_if(self, node: IfNode):
        pass

    @abstractmethod
    def visit_while(self, node: WhileNode):
        pass

    @abstractmethod
    def visit_return(self, node: ReturnNode):
        pass

    @abstractmethod
    def visit_read(self, node: ReadNode):
        pass

    @abstractmethod
    def visit_print(self, node: PrintNode):
        pass

    @abstractmethod
    def visit_condition(self, node: ConditionNode):
        pass

    @abstractmethod
    def visit_expr(self, node: ExprNode):
        pass

    @abstractmethod
    def visit_term(self, node: TermNode):
        pass

    @abstractmethod
    def visit_factor(self, node: FactorNode):
        pass

    @abstractmethod
    def visit_designator(self, node: DesignatorNode):
        pass

    @abstractmethod
    def visit_number(self, node: NumberNode):
        pass

    @abstractmethod
    def visit_char_const(self, node: CharConstNode):
        pass

    @abstractmethod
    def visit_new(self, node: NewNode):
        pass

    @abstractmethod
    def visit_call_factor(self, node: CallFactorNode):
        pass

    @abstractmethod
    def visit_empty_stmt(self, node: EmptyStmtNode):
        pass


class ASTPrinter(ASTVisitor):
    """Prints the AST as a formatted text tree."""

    def __init__(self):
        self.output = []
        self.indent = 0

    def _write(self, text: str):
        self.output.append("  " * self.indent + text)

    def get_output(self) -> str:
        return "\n".join(self.output)

    def visit_program(self, node: ProgramNode):
        self._write(f"Program: {node.name}")
        self.indent += 1
        for decl in node.declarations:
            decl.accept(self)
        for method in node.methods:
            method.accept(self)
        self.indent -= 1

    def visit_const_decl(self, node: ConstDeclNode):
        self._write(f"ConstDecl: {node.const_type} {node.name} = {node.value}")

    def visit_var_decl(self, node: VarDeclNode):
        arr = "[]" if node.is_array else ""
        self._write(f"VarDecl: {node.var_type}{arr} {', '.join(node.names)}")

    def visit_class_decl(self, node: ClassDeclNode):
        self._write(f"ClassDecl: {node.name}")
        self.indent += 1
        for field in node.fields:
            field.accept(self)
        self.indent -= 1

    def visit_method_decl(self, node: MethodDeclNode):
        params = ", ".join(f"{p.param_type}{'[]' if p.is_array else ''} {p.name}" for p in node.params)
        self._write(f"MethodDecl: {node.return_type} {node.name}({params})")
        self.indent += 1
        for local in node.locals:
            local.accept(self)
        if node.body:
            node.body.accept(self)
        self.indent -= 1

    def visit_param(self, node: ParamNode):
        arr = "[]" if node.is_array else ""
        self._write(f"Param: {node.param_type}{arr} {node.name}")

    def visit_block(self, node: BlockNode):
        self._write("Block:")
        self.indent += 1
        for stmt in node.statements:
            stmt.accept(self)
        self.indent -= 1

    def visit_assign(self, node: AssignNode):
        self._write("Assign:")
        self.indent += 1
        node.designator.accept(self)
        self._write("=")
        node.expr.accept(self)
        self.indent -= 1

    def visit_call(self, node: CallNode):
        self._write("CallStmt:")
        self.indent += 1
        node.designator.accept(self)
        for arg in node.args:
            arg.accept(self)
        self.indent -= 1

    def visit_if(self, node: IfNode):
        self._write("If:")
        self.indent += 1
        node.condition.accept(self)
        self._write("Then:")
        self.indent += 1
        node.then_stmt.accept(self)
        self.indent -= 1
        if node.else_stmt:
            self._write("Else:")
            self.indent += 1
            node.else_stmt.accept(self)
            self.indent -= 1
        self.indent -= 1

    def visit_while(self, node: WhileNode):
        self._write("While:")
        self.indent += 1
        node.condition.accept(self)
        node.body.accept(self)
        self.indent -= 1

    def visit_return(self, node: ReturnNode):
        if node.expr:
            self._write(f"Return:")
            self.indent += 1
            node.expr.accept(self)
            self.indent -= 1
        else:
            self._write("Return (void)")

    def visit_read(self, node: ReadNode):
        self._write("Read:")
        self.indent += 1
        node.designator.accept(self)
        self.indent -= 1

    def visit_print(self, node: PrintNode):
        width = f", width={node.width}" if node.width else ""
        self._write(f"Print{width}:")
        self.indent += 1
        node.expr.accept(self)
        self.indent -= 1

    def visit_condition(self, node: ConditionNode):
        self._write(f"Condition: {node.relop}")
        self.indent += 1
        node.left.accept(self)
        node.right.accept(self)
        self.indent -= 1

    def visit_expr(self, node: ExprNode):
        if node.unary:
            self._write(f"UnaryExpr: {node.op}")
            self.indent += 1
            if node.left:
                node.left.accept(self)
            self.indent -= 1
        elif node.op:
            self._write(f"BinaryExpr: {node.op}")
            self.indent += 1
            if node.left:
                node.left.accept(self)
            if node.right:
                node.right.accept(self)
            self.indent -= 1
        elif node.left:
            node.left.accept(self)

    def visit_term(self, node: TermNode):
        if node.op:
            self._write(f"Term: {node.op}")
            self.indent += 1
            node.left.accept(self)
            node.right.accept(self)
            self.indent -= 1
        elif node.left:
            node.left.accept(self)

    def visit_factor(self, node: FactorNode):
        self._write(f"Factor: {node.__class__.__name__}")

    def visit_designator(self, node: DesignatorNode):
        sel_str = ""
        for s in node.selectors:
            if isinstance(s, str):
                sel_str += f".{s}"
            else:
                sel_str += "[index]"
        self._write(f"Designator: {node.name}{sel_str}")

    def visit_number(self, node: NumberNode):
        self._write(f"Number: {node.value}")

    def visit_char_const(self, node: CharConstNode):
        self._write(f"CharConst: '{chr(node.value) if 32 <= node.value <= 126 else '?' }' ({node.value})")

    def visit_new(self, node: NewNode):
        if node.size_expr:
            self._write(f"New: {node.new_type}[]")
            self.indent += 1
            node.size_expr.accept(self)
            self.indent -= 1
        else:
            self._write(f"New: {node.new_type}")

    def visit_call_factor(self, node: CallFactorNode):
        self._write("CallFactor:")
        self.indent += 1
        node.designator.accept(self)
        for arg in node.args:
            arg.accept(self)
        self.indent -= 1

    def visit_empty_stmt(self, node: EmptyStmtNode):
        self._write("EmptyStmt")


def print_ast(node: ASTNode) -> str:
    """Utility function to print an AST as formatted text."""
    printer = ASTPrinter()
    node.accept(printer)
    return printer.get_output()
