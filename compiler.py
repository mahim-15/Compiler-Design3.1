"""
Funny BroLang Studio
====================
 compiler visualizer with a Tkinter GUI.


"""

import io
import re
import sys
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

# ============================================================
# SECTION: LEXICAL ANALYSIS / TOKEN DEFINITION
# ------------------------------------------------------------

TOKEN_RULES = [
    ("EQ", r"=="),
    ("NE", r"!="),
    ("GE", r">="),
    ("LE", r"<="),
    ("ASSIGN", r"="),
    ("GT", r">"),
    ("LT", r"<"),
    ("NUMBER", r"\d+(?:\.\d+)?"),
    ("STRING", r"\"([^\"\\]|\\.)*\"|'([^'\\]|\\.)*'"),
    ("LBRACE", r"\{"),
    ("RBRACE", r"\}"),
    ("LPAREN", r"\("),
    ("RPAREN", r"\)"),
    ("COMMA", r","),
    ("PLUS", r"\+"),
    ("MINUS", r"-"),
    ("STAR", r"\*"),
    ("SLASH", r"/"),
    ("SEMICOLON", r";"),
    ("NEWLINE", r"\n"),
    ("SPACE", r"[ \t\r]+"),
    ("COMMENT", r"#.*|//.*"),
    ("IDENT", r"[\w\u0980-\u09FF]+"),
]
TOKEN_REGEX = re.compile("|".join(f"(?P<{name}>{pattern})" for name, pattern in TOKEN_RULES))

KEYWORDS = {
    "bro": "LET",
    "dekhao": "DEKHAO",
    "jodi_bro": "IF",
    "taile_bro": "THEN",
    "na_bro": "ELSE",
    "ghurbo_bro": "WHILE",

    "show": "SHOW",
    "check": "IF",
    "thenbro": "THEN",
    "elsebro": "ELSE",
    "loopbro": "WHILE",
}
# Token class: lexer 

# ============================================================
# SECTION: TOKEN DATA STRUCTURE
# ------------------------------------------------------------
# Each Token stores token type, original text, position, line, and column.
# ============================================================

@dataclass
class Token:
    kind: str
    value: str
    pos: int
    line: int
    col: int

# ============================================================
# SECTION: POSITION HELPER
# ============================================================

def line_col(source: str, pos: int) -> Tuple[int, int]:
    line = source.count("\n", 0, pos) + 1
    last_newline = source.rfind("\n", 0, pos)
    col = pos - last_newline
    return line, col

# ============================================================
# SECTION: LEXER FUNCTION
# ============================================================

def lex(source: str) -> List[Token]:
    tokens: List[Token] = []
    pos = 0
    for match in TOKEN_REGEX.finditer(source):
        kind = match.lastgroup or ""
        value = match.group()
        start = match.start()
        if start != pos:
            line, col = line_col(source, pos)
            bad = source[pos:start]
            raise SyntaxError(f"Unknown character near line {line}, col {col}: {bad!r}")
        pos = match.end()
        if kind in ("SPACE", "COMMENT"):
            continue
        line, col = line_col(source, start)
        if kind == "IDENT":
            kind = KEYWORDS.get(value.lower(), "IDENT")
        tokens.append(Token(kind, value, start, line, col))
    if pos != len(source):
        line, col = line_col(source, pos)
        raise SyntaxError(f"Unexpected text near line {line}, col {col}")
    line, col = line_col(source, pos)
    tokens.append(Token("EOF", "", pos, line, col))
    return tokens

# ============================================================
# SECTION: AST EXPRESSION NODES
# ------------------------------------------------------------
# These classes represent expressions in the program.
# Expression examples: 10, "hello", x, x + 5, jiggesh("Name?").
# ============================================================

class Expr:
    pass
@dataclass
class Number(Expr):
    value: str
@dataclass
class String(Expr):
    value: str
@dataclass
class Variable(Expr):
    name: str
@dataclass
class Binary(Expr):
    left: Expr
    op: str
    right: Expr
@dataclass
class FunctionCall(Expr):
    name: str
    args: List[Expr]

# ============================================================
# SECTION: AST STATEMENT NODES
# ------------------------------------------------------------
# These classes represent complete instructions/statements.
# Statement examples: bro x = 10, x = x + 1, bro dekhao(x), if/loop blocks.
# ============================================================

class Statement:
    pass
@dataclass
class Let(Statement):
    name: str
    value: Expr
@dataclass
class Assign(Statement):
    name: str
    value: Expr
@dataclass
class Show(Statement):
    values: List[Expr]
@dataclass
class Block(Statement):
    statements: List[Statement]
@dataclass
class IfElse(Statement):
    condition: Expr
    if_block: Block
    else_block: Optional[Block]
@dataclass
class WhileLoop(Statement):
    condition: Expr
    body: Block

# ============================================================
# SECTION: SYNTAX ANALYSIS / PARSER
# ------------------------------------------------------------
# The parser receives tokens from the lexer and builds an AST.

# ============================================================

class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.index = 0
    # Returns the token currently being processed.
    def current(self) -> Token:
        return self.tokens[self.index]
    # Looks ahead without consuming the token.
    def next_token(self, offset: int = 1) -> Token:
        index = min(self.index + offset, len(self.tokens) - 1)
        return self.tokens[index]
    # Consumes the current token if it matches the expected kind.
    def eat(self, kind: Optional[str] = None) -> Token:
        token = self.current()
        if kind and token.kind != kind:
            raise SyntaxError(
                f"Expected {kind}, got {token.kind} near line {token.line}, col {token.col}"
            )
        self.index += 1
        return token
    # Skips newlines and semicolons between statements.
    def skip_separators(self):
        while self.current().kind in ("NEWLINE", "SEMICOLON"):
            self.eat()
    # Parses the full program and returns the root Block node.
    def parse(self) -> Block:
        statements: List[Statement] = []
        while self.current().kind != "EOF":
            self.skip_separators()
            if self.current().kind == "EOF":
                break
            statements.append(self.parse_statement())
            self.skip_separators()
        return Block(statements)
    # Decides which statement parser to call based on the current token.
    def parse_statement(self) -> Statement:
        token = self.current()
        if token.kind == "LET" and self.next_token().kind == "DEKHAO":
            return self.parse_show()
        if token.kind == "LET":
            return self.parse_let()
        if token.kind in ("SHOW", "DEKHAO"):
            return self.parse_show()
        if token.kind == "IF":
            return self.parse_if()
        if token.kind == "WHILE":
            return self.parse_while()
        if token.kind == "IDENT" and self.next_token().kind == "ASSIGN":
            return self.parse_assign()
        if token.kind == "LBRACE":
            return self.parse_block()
        raise SyntaxError(f"Unexpected token {token.kind} near line {token.line}, col {token.col}")
    # Parses variable declaration: bro x = value.
    def parse_let(self) -> Let:
        self.eat("LET")
        name = self.eat("IDENT").value
        self.eat("ASSIGN")
        value = self.parse_expression()
        return Let(name, value)
    # Parses reassignment: x = value.
    def parse_assign(self) -> Assign:
        name = self.eat("IDENT").value
        self.eat("ASSIGN")
        value = self.parse_expression()
        return Assign(name, value)
    # Parses output statement: bro dekhao(...) or show(...).
    def parse_show(self) -> Show:
        if self.current().kind == "LET" and self.next_token().kind == "DEKHAO":
            self.eat("LET")
            self.eat("DEKHAO")
        elif self.current().kind in ("SHOW", "DEKHAO"):
            self.eat()
        else:
            token = self.current()
            raise SyntaxError(f"Expected bro dekhao/show near line {token.line}, col {token.col}")
        values: List[Expr] = []
        if self.current().kind == "LPAREN":
            self.eat("LPAREN")
            if self.current().kind != "RPAREN":
                values.append(self.parse_expression())
                while self.current().kind == "COMMA":
                    self.eat("COMMA")
                    values.append(self.parse_expression())
            self.eat("RPAREN")
        else:
            values.append(self.parse_expression())
        return Show(values)
    # Parses if/else statement using jodi_bro/taile_bro/na_bro.
    def parse_if(self) -> IfElse:
        self.eat("IF")
        condition = self.parse_condition()
        if self.current().kind == "THEN":
            self.eat("THEN")
        if_block = self.parse_block_or_statement()
        else_block = None
        if self.current().kind == "ELSE":
            self.eat("ELSE")
            else_block = self.parse_block_or_statement()
        return IfElse(condition, if_block, else_block)
    # Parses loop statement using ghurbo_bro.
    def parse_while(self) -> WhileLoop:
        self.eat("WHILE")
        if self.current().kind == "LPAREN":
            self.eat("LPAREN")
            condition = self.parse_expression()
            self.eat("RPAREN")
        else:
            condition = self.parse_condition()
        body = self.parse_block_or_statement()
        return WhileLoop(condition, body)
    def parse_block_or_statement(self) -> Block:
        if self.current().kind == "LBRACE":
            return self.parse_block()
        return Block([self.parse_statement()])
    # Parses statements inside braces { ... }.
    def parse_block(self) -> Block:
        self.eat("LBRACE")
        statements: List[Statement] = []
        while self.current().kind != "RBRACE":
            if self.current().kind == "EOF":
                raise SyntaxError("Missing closing brace }")
            self.skip_separators()
            if self.current().kind == "RBRACE":
                break
            statements.append(self.parse_statement())
            self.skip_separators()
        self.eat("RBRACE")
        return Block(statements)
    def parse_condition(self) -> Expr:
        if self.current().kind == "IDENT" and self.next_token().kind == "ASSIGN":
            left = Variable(self.eat("IDENT").value)
            self.eat("ASSIGN")
            right = self.parse_addition()
            return Binary(left, "EQ", right)
        return self.parse_comparison()
    # Starts expression parsing.
    def parse_expression(self) -> Expr:
        return self.parse_comparison()
    def parse_comparison(self) -> Expr:
        left = self.parse_addition()
        while self.current().kind in ("EQ", "NE", "GT", "LT", "GE", "LE"):
            op = self.eat().kind
            right = self.parse_addition()
            left = Binary(left, op, right)
        return left
    def parse_addition(self) -> Expr:
        left = self.parse_multiplication()
        while self.current().kind in ("PLUS", "MINUS"):
            op = self.eat().kind
            right = self.parse_multiplication()
            left = Binary(left, op, right)
        return left
    def parse_multiplication(self) -> Expr:
        left = self.parse_unary()
        while self.current().kind in ("STAR", "SLASH"):
            op = self.eat().kind
            right = self.parse_unary()
            left = Binary(left, op, right)
        return left
    def parse_unary(self) -> Expr:
        if self.current().kind == "MINUS":
            self.eat("MINUS")
            return Binary(Number("0"), "MINUS", self.parse_unary())
        return self.parse_primary()
    # Parses basic values: number, string, variable, function call, brackets.
    def parse_primary(self) -> Expr:
        token = self.current()
        if token.kind == "NUMBER":
            return Number(self.eat().value)
        if token.kind == "STRING":
            return String(self.eat().value)
        if token.kind == "IDENT":
            name = self.eat("IDENT").value
            if self.current().kind == "LPAREN":
                self.eat("LPAREN")
                args: List[Expr] = []
                if self.current().kind != "RPAREN":
                    args.append(self.parse_expression())
                    while self.current().kind == "COMMA":
                        self.eat("COMMA")
                        args.append(self.parse_expression())
                self.eat("RPAREN")
                return FunctionCall(name, args)
            return Variable(name)
        if token.kind == "LPAREN":
            self.eat("LPAREN")
            expr = self.parse_expression()
            self.eat("RPAREN")
            return expr
        raise SyntaxError(
            f"Unexpected token {token.kind} in expression near line {token.line}, col {token.col}"
        )

# ============================================================
# SECTION: SEMANTIC ANALYSIS SETUP
# ------------------------------------------------------------
# ============================================================

ValueType = str  # number | string | bool | unknown

# ============================================================
# This function tries to find the type of an expression.
# Possible types: number, string, bool, unknown.
# ============================================================

def infer_type(expr: Expr, symbols: Dict[str, ValueType], errors: List[str]) -> ValueType:
    if isinstance(expr, Number):
        return "number"
    if isinstance(expr, String):
        return "string"
    if isinstance(expr, Variable):
        if expr.name not in symbols:
            errors.append(f"Undefined variable: {expr.name}")
            return "unknown"
        return symbols[expr.name]
    if isinstance(expr, FunctionCall):
        if expr.name in ("likho", "jiggesh"):
            if len(expr.args) > 1:
                errors.append("likho() accepts zero or one prompt")
            if len(expr.args) == 1:
                prompt_type = infer_type(expr.args[0], symbols, errors)
                if prompt_type not in ("string", "unknown"):
                    errors.append("likho() prompt should be string")
            return "string"
        if expr.name == "len":
            if len(expr.args) != 1:
                errors.append("len() needs exactly one argument")
            elif infer_type(expr.args[0], symbols, errors) == "unknown":
                pass
            return "number"
        errors.append(f"Unknown function: {expr.name}")
        return "unknown"
    if isinstance(expr, Binary):
        left_type = infer_type(expr.left, symbols, errors)
        right_type = infer_type(expr.right, symbols, errors)
        if expr.op == "PLUS":
            if left_type == "number" and right_type == "number":
                return "number"
            if left_type == "string" or right_type == "string":
                return "string"
            return "unknown"
        if expr.op in ("MINUS", "STAR", "SLASH"):
            if left_type == "number" and right_type == "number":
                return "number"
            if "unknown" not in (left_type, right_type):
                errors.append(f"Arithmetic needs numbers, got {left_type} and {right_type}")
            return "unknown"
        if expr.op in ("EQ", "NE"):
            return "bool"
        if expr.op in ("GT", "LT", "GE", "LE"):
            if left_type != "number" or right_type != "number":
                if "unknown" not in (left_type, right_type):
                    errors.append(f"Comparison needs numbers, got {left_type} and {right_type}")
            return "bool"
    return "unknown"

# ============================================================
# SECTION: SEMANTIC ANALYZER
# ------------------------------------------------------------
# This walks through the AST and builds a symbol table.
# It also collects semantic errors.
# ============================================================

def semantic_analysis(ast: Block) -> Tuple[Dict[str, ValueType], List[str]]:
    symbols: Dict[str, ValueType] = {}
    errors: List[str] = []
    def check_statement(statement: Statement):
        if isinstance(statement, Let):
            value_type = infer_type(statement.value, symbols, errors)
            if statement.name in symbols:
                errors.append(f"Redeclared variable: {statement.name}")
            symbols[statement.name] = value_type
        elif isinstance(statement, Assign):
            value_type = infer_type(statement.value, symbols, errors)
            if statement.name not in symbols:
                errors.append(f"Assign to undeclared variable: {statement.name}")
            else:
                symbols[statement.name] = value_type
        elif isinstance(statement, Show):
            for value in statement.values:
                infer_type(value, symbols, errors)
        elif isinstance(statement, IfElse):
            cond_type = infer_type(statement.condition, symbols, errors)
            if cond_type not in ("bool", "number", "unknown"):
                errors.append("check condition should be bool or number")
            for child in statement.if_block.statements:
                check_statement(child)
            if statement.else_block:
                for child in statement.else_block.statements:
                    check_statement(child)
        elif isinstance(statement, WhileLoop):
            cond_type = infer_type(statement.condition, symbols, errors)
            if cond_type not in ("bool", "number", "unknown"):
                errors.append("loopbro condition should be bool or number")
            for child in statement.body.statements:
                check_statement(child)
        elif isinstance(statement, Block):
            for child in statement.statements:
                check_statement(child)
    for statement in ast.statements:
        check_statement(statement)
    return symbols, errors

# ============================================================
# SECTION: INTERMEDIATE CODE / TAC SETUP
# ------------------------------------------------------------
# TAC means Three Address Code.
# Temporary variables like t1, t2, t3 are used for intermediate results.
# ============================================================

TempCounter = 0
def new_temp() -> str:
    global TempCounter
    TempCounter += 1
    return f"t{TempCounter}"

# ============================================================
# SECTION: TAC GENERATION FOR EXPRESSIONS
# ------------------------------------------------------------
# This converts expressions into intermediate instructions.
# Example: x + 5 becomes binop t1, PLUS, x, 5.
# ============================================================

def make_tac_expr(expr: Expr, tac: List[Tuple[str, Tuple[Any, ...]]]) -> str:
    if isinstance(expr, Number):
        return expr.value
    if isinstance(expr, String):
        return expr.value
    if isinstance(expr, Variable):
        return expr.name
    if isinstance(expr, FunctionCall):
        if expr.name in ("likho", "jiggesh"):
            prompt = '""'
            if expr.args:
                prompt = make_tac_expr(expr.args[0], tac)
            temp = new_temp()
            tac.append(("input", (temp, prompt)))
            return temp
        if expr.name == "len":
            arg = make_tac_expr(expr.args[0], tac) if expr.args else '""'
            temp = new_temp()
            tac.append(("len", (temp, arg)))
            return temp
        temp = new_temp()
        tac.append(("unknown_call", (temp, expr.name)))
        return temp
    if isinstance(expr, Binary):
        left = make_tac_expr(expr.left, tac)
        right = make_tac_expr(expr.right, tac)
        temp = new_temp()
        tac.append(("binop", (temp, expr.op, left, right)))
        return temp
    raise RuntimeError("Unknown expression")

# ============================================================
# SECTION: TAC GENERATION FOR STATEMENTS
# ------------------------------------------------------------
# This converts the AST into TAC instructions.
# If/else and loop statements are handled using labels and jumps.
# ============================================================

def make_tac(ast: Block) -> List[Tuple[str, Tuple[Any, ...]]]:
    global TempCounter
    TempCounter = 0
    tac: List[Tuple[str, Tuple[Any, ...]]] = []
    label_count = 0
    def new_label(prefix: str) -> str:
        nonlocal label_count
        label_count += 1
        return f"{prefix}{label_count}"
    def emit(op: str, *args: Any):
        tac.append((op, args))
    def make_statement(statement: Statement):
        if isinstance(statement, Let):
            value = make_tac_expr(statement.value, tac)
            emit("assign", statement.name, value)
        elif isinstance(statement, Assign):
            value = make_tac_expr(statement.value, tac)
            emit("assign", statement.name, value)
        elif isinstance(statement, Show):
            values = [make_tac_expr(value, tac) for value in statement.values]
            for value in values:
                emit("param", value)
            emit("call_show", len(values))
        elif isinstance(statement, IfElse):
            else_label = new_label("ELSE")
            end_label = new_label("END")
            condition = make_tac_expr(statement.condition, tac)
            emit("jump_if_zero", condition, else_label)
            for child in statement.if_block.statements:
                make_statement(child)
            emit("jump", end_label)
            emit("label", else_label)
            if statement.else_block:
                for child in statement.else_block.statements:
                    make_statement(child)
            emit("label", end_label)
        elif isinstance(statement, WhileLoop):
            start_label = new_label("LOOP")
            end_label = new_label("ENDLOOP")
            emit("label", start_label)
            condition = make_tac_expr(statement.condition, tac)
            emit("jump_if_zero", condition, end_label)
            for child in statement.body.statements:
                make_statement(child)
            emit("jump", start_label)
            emit("label", end_label)
        elif isinstance(statement, Block):
            for child in statement.statements:
                make_statement(child)
    for statement in ast.statements:
        make_statement(statement)
    return tac

# ============================================================
# SECTION: MACHINE CODE HELPER FUNCTIONS
# ------------------------------------------------------------
# These helpers detect constants and convert text literals into real values.
# ============================================================

def is_literal(value: Any) -> bool:
    text = str(value)
    return bool(
        re.fullmatch(r"\d+(?:\.\d+)?", text)
        or re.fullmatch(r"\"([^\"\\]|\\.)*\"|'([^'\\]|\\.)*'", text)
    )
def literal_value(value: Any) -> Any:
    text = str(value)
    if re.fullmatch(r"\d+(?:\.\d+)?", text):
        return float(text) if "." in text else int(text)
    if re.fullmatch(r"\"([^\"\\]|\\.)*\"|'([^'\\]|\\.)*'", text):
        return eval(text)
    return value

# ============================================================
# SECTION: MACHINE CODE GENERATION
# ------------------------------------------------------------
# This converts TAC into simple stack-machine instructions.
# Example: assign x, 10 becomes PUSH 10 and STORE x.
# ============================================================

def make_machine_code(tac: List[Tuple[str, Tuple[Any, ...]]]) -> List[Tuple[str, Tuple[Any, ...]]]:
    machine: List[Tuple[str, Tuple[Any, ...]]] = []
    labels: Dict[str, int] = {}
    def load(value: Any):
        if is_literal(value):
            machine.append(("PUSH", (value,)))
        else:
            machine.append(("LOAD", (value,)))
    for op, args in tac:
        if op == "assign":
            name, value = args
            load(value)
            machine.append(("STORE", (name,)))
        elif op == "binop":
            target, operator, left, right = args
            load(left)
            load(right)
            op_map = {
                "PLUS": "ADD",
                "MINUS": "SUB",
                "STAR": "MUL",
                "SLASH": "DIV",
                "EQ": "CMP_EQ",
                "NE": "CMP_NE",
                "GT": "CMP_GT",
                "LT": "CMP_LT",
                "GE": "CMP_GE",
                "LE": "CMP_LE",
            }
            machine.append((op_map[operator], ()))
            machine.append(("STORE", (target,)))
        elif op == "input":
            target, prompt = args
            load(prompt)
            machine.append(("INPUT", (target,)))
        elif op == "len":
            target, value = args
            load(value)
            machine.append(("LEN", ()))
            machine.append(("STORE", (target,)))
        elif op == "param":
            (value,) = args
            load(value)
        elif op == "call_show":
            (count,) = args
            machine.append(("PRINT", (count,)))
        elif op == "jump_if_zero":
            condition, label = args
            load(condition)
            machine.append(("JZ", (label,)))
        elif op == "jump":
            (label,) = args
            machine.append(("JUMP", (label,)))
        elif op == "label":
            (label,) = args
            machine.append(("LABEL", (label,)))
        else:
            machine.append(("NOP", ()))
    for index, (op, args) in enumerate(machine):
        if op == "LABEL":
            labels[str(args[0])] = index
    resolved: List[Tuple[str, Tuple[Any, ...]]] = []
    for op, args in machine:
        if op in ("JUMP", "JZ"):
            label = str(args[0])
            resolved.append((op, (labels.get(label, -1),)))
        else:
            resolved.append((op, args))
    return resolved

# ============================================================
# SECTION: STACK VM EXECUTION
# ------------------------------------------------------------
# This is the virtual machine runner.
# It executes machine code using stack, memory, output, and instruction pointer.
# ============================================================

def run_machine(
    machine: List[Tuple[str, Tuple[Any, ...]]],
    input_provider: Callable[[str], str],
) -> Tuple[str, Optional[str], Dict[str, Any]]:
    stack: List[Any] = []
    memory: Dict[str, Any] = {}
    output = io.StringIO()
    ip = 0
    try:
        while ip < len(machine):
            op, args = machine[ip]
            if op == "PUSH":
                stack.append(literal_value(args[0]))
            elif op == "LOAD":
                stack.append(memory.get(str(args[0])))
            elif op == "STORE":
                memory[str(args[0])] = stack.pop()
            elif op in ("ADD", "SUB", "MUL", "DIV"):
                right = stack.pop()
                left = stack.pop()
                if op == "ADD":
                    if isinstance(left, str) or isinstance(right, str):
                        stack.append(str(left) + str(right))
                    else:
                        stack.append(left + right)
                elif op == "SUB":
                    stack.append(left - right)
                elif op == "MUL":
                    stack.append(left * right)
                elif op == "DIV":
                    stack.append(left / right)
            elif op.startswith("CMP_"):
                right = stack.pop()
                left = stack.pop()
                result = {
                    "CMP_EQ": left == right,
                    "CMP_NE": left != right,
                    "CMP_GT": left > right,
                    "CMP_LT": left < right,
                    "CMP_GE": left >= right,
                    "CMP_LE": left <= right,
                }[op]
                stack.append(1 if result else 0)
            elif op == "INPUT":
                prompt = stack.pop() if stack else ""
                memory[str(args[0])] = input_provider(str(prompt))
            elif op == "LEN":
                value = stack.pop()
                stack.append(len(str(value)))
            elif op == "PRINT":
                count = int(args[0])
                values = [stack.pop() for _ in range(count)][::-1]
                print(*values, file=output)
            elif op == "JUMP":
                target = int(args[0])
                if target < 0:
                    raise RuntimeError("Bad jump target")
                ip = target
                continue
            elif op == "JZ":
                target = int(args[0])
                value = stack.pop()
                if not value:
                    if target < 0:
                        raise RuntimeError("Bad jump target")
                    ip = target
                    continue
            elif op in ("LABEL", "NOP"):
                pass
            else:
                raise RuntimeError(f"Unknown machine instruction: {op}")
            ip += 1
        return output.getvalue(), None, memory
    except Exception as error:
        return output.getvalue(), f"{type(error).__name__}: {error}", memory

# ============================================================
# SECTION: OUTPUT FORMATTERS
# ------------------------------------------------------------
# These helper functions convert compiler data into readable text.
# The GUI uses these strings in output panels.
# ============================================================

def show_tokens(tokens: List[Token]) -> str:
    lines = []
    for token in tokens:
        if token.kind == "EOF":
            continue
        lines.append(f"{token.kind:<10} {token.value:<15} line={token.line:<3} col={token.col}")
    return "\n".join(lines) or "<empty>"
def show_ast(node: Union[Block, Statement, Expr, None], indent: int = 0) -> str:
    pad = "  " * indent
    if node is None:
        return pad + "<none>"
    if isinstance(node, Block):
        lines = [pad + "Block"]
        for child in node.statements:
            lines.append(show_ast(child, indent + 1))
        return "\n".join(lines)
    if isinstance(node, Let):
        return f"{pad}Let {node.name}\n{show_ast(node.value, indent + 1)}"
    if isinstance(node, Assign):
        return f"{pad}Assign {node.name}\n{show_ast(node.value, indent + 1)}"
    if isinstance(node, Show):
        lines = [pad + "Bro Dekhao"]
        for value in node.values:
            lines.append(show_ast(value, indent + 1))
        return "\n".join(lines)
    if isinstance(node, IfElse):
        return (
            f"{pad}IfElse\n"
            f"{pad}  Condition:\n{show_ast(node.condition, indent + 2)}\n"
            f"{pad}  If Block:\n{show_ast(node.if_block, indent + 2)}\n"
            f"{pad}  Else Block:\n{show_ast(node.else_block, indent + 2)}"
        )
    if isinstance(node, WhileLoop):
        return (
            f"{pad}WhileLoop\n"
            f"{pad}  Condition:\n{show_ast(node.condition, indent + 2)}\n"
            f"{pad}  Body:\n{show_ast(node.body, indent + 2)}"
        )
    if isinstance(node, Number):
        return f"{pad}Number({node.value})"
    if isinstance(node, String):
        return f"{pad}String({node.value})"
    if isinstance(node, Variable):
        return f"{pad}Variable({node.name})"
    if isinstance(node, FunctionCall):
        lines = [f"{pad}FunctionCall({node.name})"]
        for arg in node.args:
            lines.append(show_ast(arg, indent + 1))
        return "\n".join(lines)
    if isinstance(node, Binary):
        return (
            f"{pad}Binary({node.op})\n"
            f"{show_ast(node.left, indent + 1)}\n"
            f"{show_ast(node.right, indent + 1)}"
        )
    return pad + str(node)
def show_semantic(
    symbols: Dict[str, ValueType],
    errors: List[str],
    memory: Optional[Dict[str, Any]] = None,
) -> str:
    lines = ["SYMBOL TABLE", "------------", f"{'Name':<12} {'Type':<10} Value", "-" * 36]
    if symbols:
        for name, value_type in symbols.items():
            value = ""
            if memory is not None and name in memory:
                value = repr(memory[name])
            lines.append(f"{name:<12} {value_type:<10} {value}")
    else:
        lines.append("<none>")
    lines += ["", "SEMANTIC ERRORS", "---------------"]
    if errors:
        for error in errors:
            lines.append("- " + error)
    else:
        lines.append("<none>")
    return "\n".join(lines)
def show_code(code: List[Tuple[str, Tuple[Any, ...]]]) -> str:
    if not code:
        return "<empty>"
    lines = []
    for index, (op, args) in enumerate(code):
        lines.append(f"{index:03d}: {op:<14} {', '.join(map(str, args))}")
    return "\n".join(lines)
def show_memory(memory: Dict[str, Any]) -> str:
    if not memory:
        return "<empty>"
    lines = ["VARIABLE MEMORY", "---------------"]
    for name, value in memory.items():
        lines.append(f"{name:<12} = {value!r}")
    return "\n".join(lines)

# ============================================================
# SECTION: PARSE TREE HELPERS
# ------------------------------------------------------------
# These functions convert AST nodes into GUI TreeView nodes.
# This is what makes the Parse Tree panel expandable.
# ============================================================

def tree_text(node: Union[Block, Statement, Expr, None]) -> str:
    return show_ast(node)

def node_title(node: Union[Block, Statement, Expr, None]) -> str:
    if node is None:
        return "<none>"
    if isinstance(node, Block):
        return "Block"
    if isinstance(node, Let):
        return f"Let: {node.name}"
    if isinstance(node, Assign):
        return f"Assign: {node.name}"
    if isinstance(node, Show):
        return "Bro Dekhao"
    if isinstance(node, IfElse):
        return "IfElse"
    if isinstance(node, WhileLoop):
        return "WhileLoop"
    if isinstance(node, Number):
        return f"Number: {node.value}"
    if isinstance(node, String):
        return f"String: {node.value}"
    if isinstance(node, Variable):
        return f"Variable: {node.name}"
    if isinstance(node, FunctionCall):
        return f"Function: {node.name}"
    if isinstance(node, Binary):
        return f"Binary: {node.op}"
    return type(node).__name__

def fill_tree(tree: ttk.Treeview, parent: str, node: Union[Block, Statement, Expr, None]):
    item = tree.insert(parent, "end", text=node_title(node), open=True)
    if node is None:
        return
    if isinstance(node, Block):
        for child in node.statements:
            fill_tree(tree, item, child)
    elif isinstance(node, (Let, Assign)):
        fill_tree(tree, item, node.value)
    elif isinstance(node, Show):
        for value in node.values:
            fill_tree(tree, item, value)
    elif isinstance(node, IfElse):
        cond = tree.insert(item, "end", text="Condition", open=True)
        fill_tree(tree, cond, node.condition)
        yes = tree.insert(item, "end", text="If Block", open=True)
        fill_tree(tree, yes, node.if_block)
        no = tree.insert(item, "end", text="Else Block", open=True)
        fill_tree(tree, no, node.else_block)
    elif isinstance(node, WhileLoop):
        cond = tree.insert(item, "end", text="Condition", open=True)
        fill_tree(tree, cond, node.condition)
        body = tree.insert(item, "end", text="Body", open=True)
        fill_tree(tree, body, node.body)
    elif isinstance(node, FunctionCall):
        for arg in node.args:
            fill_tree(tree, item, arg)
    elif isinstance(node, Binary):
        fill_tree(tree, item, node.left)
        fill_tree(tree, item, node.right)

# ============================================================
# SECTION: SAMPLE PROGRAMS
# ------------------------------------------------------------
# These sample codes are loaded into the editor from the sidebar buttons.
# They demonstrate input, output, if/else, loop, semantic table, and machine code.
# ============================================================


# ------------------------------------------------------------
# Personalization note:
# The funny keywords such as bro dekhao, jiggesh, jodi_bro,
# taile_bro, na_bro, and ghurbo_bro are custom language choices.
# You can explain these as your own BroLang syntax design.
# ------------------------------------------------------------

SAMPLE_1 = '''# BroLang basic demo
bro name = jiggesh("Bro, tomar naam bolo:")
bro x = 10
x = x + 5

bro dekhao("Yo " + name)
bro dekhao("x er value =", x)
bro dekhao("Name length =", len(name))
'''

SAMPLE_2 = '''# BroLang loop demo
bro x = 5
bro total = 0

jodi_bro x=5 taile_bro {
  bro dekhao("x is five, bro")
} na_bro {
  bro dekhao("x is not five")
}

ghurbo_bro (x > 0) {
  total = total + x
  bro dekhao("loop x =", x)
  x = x - 1
}

bro dekhao("Total =", total)
'''


# ============================================================
# SECTION: GUI APPLICATION
# ------------------------------------------------------------
# This class builds the complete Tkinter desktop GUI.
# It connects the editor, compiler pipeline, parse tree, output, and errors.
# ============================================================

class BroLangApp(tk.Tk):
    # Initializes the main window, theme, layout, shortcuts, and sample code.
    def __init__(self):
        super().__init__()
        self.title("Funny BroLang Studio - Visual Compiler")
        self.geometry("1160x720")
        self.minsize(950, 590)
        self.font_size = 12
        self.stage_outputs: Dict[str, str] = {}
        self.colors = {
            "bg": "#0f172a",
            "panel": "#111827",
            "panel2": "#1f2937",
            "text": "#e5e7eb",
            "muted": "#94a3b8",
            "accent": "#22d3ee",
            "green": "#86efac",
            "red": "#fca5a5",
            "yellow": "#fde68a",
            "editor": "#020617",
            "line": "#111827",
        }
        self.configure(bg=self.colors["bg"])
        self.make_style()
        self.make_layout()
        self.bind_shortcuts()
        self.load_sample(SAMPLE_1)
    # Configures Tkinter/ttk visual styles.
    def make_style(self):
        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        self.style.configure("Panel.TFrame", background=self.colors["panel"])
        self.style.configure("Bg.TFrame", background=self.colors["bg"])
        self.style.configure(
            "Title.TLabel",
            background=self.colors["panel"],
            foreground=self.colors["text"],
            font=("Segoe UI", 16, "bold"),
        )
        self.style.configure(
            "Small.TLabel",
            background=self.colors["panel"],
            foreground=self.colors["muted"],
            font=("Segoe UI", 9),
        )
        self.style.configure(
            "Section.TLabel",
            background=self.colors["panel"],
            foreground=self.colors["accent"],
            font=("Segoe UI", 10, "bold"),
        )
        self.style.configure("TButton", padding=7)
    # Builds the main GUI layout.
    def make_layout(self):
        main = ttk.Frame(self, style="Bg.TFrame")
        main.pack(fill="both", expand=True, padx=10, pady=10)
        self.make_sidebar(main)
        self.make_editor(main)
        self.make_output_area(main)
        self.make_statusbar()
    # Builds the left sidebar with buttons and syntax help.
    def make_sidebar(self, parent):
        side = ttk.Frame(parent, style="Panel.TFrame", width=180)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        ttk.Label(side, text="Funny BroLang", style="Title.TLabel").pack(anchor="w", padx=14, pady=(16, 2))
        ttk.Label(side, text="Compiler Visualizer", style="Small.TLabel").pack(anchor="w", padx=14)
        tk.Button(
            side,
            text="▶ RUN",
            command=self.run_code,
            bg=self.colors["accent"],
            fg="#001018",
            relief="flat",
            font=("Segoe UI", 11, "bold"),
            pady=9,
            cursor="hand2",
        ).pack(fill="x", padx=14, pady=(18, 8))
        buttons = [
            ("Clear", self.clear_outputs),
            ("Sample 1", lambda: self.load_sample(SAMPLE_1)),
            ("Sample 2", lambda: self.load_sample(SAMPLE_2)),
            ("Font +", self.font_up),
            ("Font -", self.font_down),
        ]
        for text, command in buttons:
            tk.Button(
                side,
                text=text,
                command=command,
                bg=self.colors["panel2"],
                fg=self.colors["text"],
                relief="flat",
                anchor="w",
                padx=12,
                pady=7,
                cursor="hand2",
            ).pack(fill="x", padx=14, pady=3)
        tk.Label(
            side,
            text=" Syntax\n\nbro x = 10\nbro dekhao(x)\njiggesh(\"Name?\")\njodi_bro x=5 taile_bro\nna_bro { ... }\nghurbo_bro (x > 0)",
            bg=self.colors["panel"],
            fg=self.colors["muted"],
            justify="left",
            font=("Consolas", 9),
        ).pack(anchor="w", padx=14, pady=(24, 8))
    # Builds the source code editor and line numbers.
    def make_editor(self, parent):
        editor_panel = ttk.Frame(parent, style="Panel.TFrame")
        editor_panel.pack(side="left", fill="both", expand=True, padx=(10, 10))
        top = ttk.Frame(editor_panel, style="Panel.TFrame")
        top.pack(fill="x", padx=10, pady=(10, 4))
        ttk.Label(top, text="Source Code", style="Section.TLabel").pack(side="left")
        self.code_info = tk.Label(
            top,
            text="",
            bg=self.colors["panel"],
            fg=self.colors["muted"],
            font=("Segoe UI", 9),
        )
        self.code_info.pack(side="right")
        body = ttk.Frame(editor_panel, style="Panel.TFrame")
        body.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.line_numbers = tk.Text(
            body,
            width=5,
            bg=self.colors["line"],
            fg=self.colors["muted"],
            relief="flat",
            state="disabled",
            padx=4,
        )
        self.line_numbers.pack(side="left", fill="y")
        self.editor = tk.Text(
            body,
            wrap="none",
            undo=True,
            bg=self.colors["editor"],
            fg=self.colors["text"],
            insertbackground=self.colors["text"],
            selectbackground="#334155",
            relief="flat",
            padx=10,
            pady=10,
        )
        self.editor.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(body, orient="vertical", command=self.sync_scroll)
        scrollbar.pack(side="right", fill="y")
        self.editor.configure(yscrollcommand=scrollbar.set)
        self.line_numbers.configure(yscrollcommand=scrollbar.set)
        self.editor.bind("<KeyRelease>", lambda event: self.after_edit())
        self.editor.bind("<<Modified>>", lambda event: self.after_edit())
        self.apply_font()
    # Builds compiler output panels and parse tree view.
    def make_output_area(self, parent):
        output_panel = ttk.Frame(parent, style="Panel.TFrame", width=420)
        output_panel.pack(side="left", fill="both")
        output_panel.pack_propagate(False)
        header = ttk.Frame(output_panel, style="Panel.TFrame")
        header.pack(fill="x", padx=10, pady=(10, 4))
        ttk.Label(header, text="Compiler Output", style="Section.TLabel").pack(side="left")
        self.stage_box = ttk.Combobox(
            header,
            values=["Tokens", "Syntax AST", "Parse Tree", "Semantic", "Intermediate Code", "Machine Code", "Memory"],
            state="readonly",
            width=20,
        )
        self.stage_box.pack(side="right")
        self.stage_box.set("Tokens")
        self.stage_box.bind("<<ComboboxSelected>>", lambda event: self.show_selected_stage())

        self.stage_holder = ttk.Frame(output_panel, style="Panel.TFrame")
        self.stage_holder.pack(fill="both", expand=True, padx=10, pady=(0, 8))

        self.stage_view = tk.Text(
            self.stage_holder,
            height=18,
            wrap="none",
            bg=self.colors["editor"],
            fg=self.colors["text"],
            insertbackground=self.colors["text"],
            selectbackground="#334155",
            relief="flat",
            padx=10,
            pady=10,
            state="disabled",
        )

        self.tree_view = ttk.Treeview(self.stage_holder, show="tree")
        self.style.configure(
            "Treeview",
            background=self.colors["editor"],
            foreground=self.colors["text"],
            fieldbackground=self.colors["editor"],
            rowheight=24,
        )
        self.stage_view.pack(fill="both", expand=True)

        ttk.Label(output_panel, text="Final Output", style="Section.TLabel").pack(anchor="w", padx=10)
        self.final_view = tk.Text(
            output_panel,
            height=7,
            wrap="word",
            bg="#03120a",
            fg=self.colors["green"],
            relief="flat",
            padx=10,
            pady=10,
            state="disabled",
        )
        self.final_view.pack(fill="both", padx=10, pady=(4, 8))
        ttk.Label(output_panel, text="Errors", style="Section.TLabel").pack(anchor="w", padx=10)
        self.error_view = tk.Text(
            output_panel,
            height=5,
            wrap="word",
            bg="#1a0508",
            fg=self.colors["red"],
            relief="flat",
            padx=10,
            pady=8,
            state="disabled",
        )
        self.error_view.pack(fill="both", padx=10, pady=(4, 10))
        self.apply_font()
    def make_statusbar(self):
        self.status = tk.Label(
            self,
            text="Ready | Ctrl+Enter to run",
            bg=self.colors["bg"],
            fg=self.colors["muted"],
            anchor="w",
            font=("Segoe UI", 9),
        )
        self.status.pack(fill="x", padx=12, pady=(0, 6))
    def bind_shortcuts(self):
        self.bind_all("<Control-Return>", lambda event: self.run_code())
        self.bind_all("<F5>", lambda event: self.run_code())
        self.bind_all("<Control-plus>", lambda event: self.font_up())
        self.bind_all("<Control-minus>", lambda event: self.font_down())
    def apply_font(self):
        mono = "Consolas" if sys.platform.startswith("win") else "DejaVu Sans Mono"
        font = (mono, self.font_size)
        for widget in [
            getattr(self, "editor", None),
            getattr(self, "line_numbers", None),
            getattr(self, "stage_view", None),
            getattr(self, "final_view", None),
            getattr(self, "error_view", None),
        ]:
            if widget:
                widget.configure(font=font)
    def font_up(self):
        self.font_size = min(22, self.font_size + 1)
        self.apply_font()
    def font_down(self):
        self.font_size = max(9, self.font_size - 1)
        self.apply_font()
    def sync_scroll(self, *args):
        self.editor.yview(*args)
        self.line_numbers.yview(*args)
    def after_edit(self):
        try:
            self.editor.tk.call(self.editor._w, "edit", "modified", 0)
        except tk.TclError:
            pass
        self.update_line_numbers()
        self.highlight_code()
    def update_line_numbers(self):
        lines = int(self.editor.index("end-1c").split(".")[0])
        text = "\n".join(f"{i:>3}" for i in range(1, lines + 1))
        self.line_numbers.config(state="normal")
        self.line_numbers.delete("1.0", "end")
        self.line_numbers.insert("1.0", text)
        self.line_numbers.config(state="disabled")
        chars = len(self.editor.get("1.0", "end-1c"))
        self.code_info.config(text=f"{lines} lines | {chars} chars")
    # Adds simple syntax highlighting using regex.
    def highlight_code(self):
        self.editor.tag_remove("keyword", "1.0", "end")
        self.editor.tag_remove("function", "1.0", "end")
        self.editor.tag_remove("string", "1.0", "end")
        self.editor.tag_remove("comment", "1.0", "end")
        self.editor.tag_remove("number", "1.0", "end")
        self.editor.tag_config("keyword", foreground="#22d3ee", font=(None, self.font_size, "bold"))
        self.editor.tag_config("function", foreground="#c084fc", font=(None, self.font_size, "bold"))
        self.editor.tag_config("string", foreground="#fde68a")
        self.editor.tag_config("comment", foreground="#64748b")
        self.editor.tag_config("number", foreground="#86efac")
        text = self.editor.get("1.0", "end-1c")
        patterns = [
            (r"#.*|//.*", "comment"),
            (r"\"([^\"\\]|\\.)*\"|'([^'\\]|\\.)*'", "string"),
            (r"\b\d+(?:\.\d+)?\b", "number"),
            (r"\b(bro|dekhao|jodi_bro|taile_bro|na_bro|ghurbo_bro|check|thenbro|elsebro|loopbro)\b", "keyword"),
            (r"\b(show|likho|jiggesh|len)\b", "function"),
        ]
        for pattern, tag in patterns:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                self.add_tag(tag, match.start(), match.end())
    def add_tag(self, tag: str, start: int, end: int):
        self.editor.tag_add(tag, self.offset_to_index(start), self.offset_to_index(end))
    def offset_to_index(self, offset: int) -> str:
        text = self.editor.get("1.0", "end-1c")
        line = text.count("\n", 0, offset) + 1
        last_newline = text.rfind("\n", 0, offset)
        col = offset - (last_newline + 1 if last_newline != -1 else 0)
        return f"{line}.{col}"
    def load_sample(self, sample: str):
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", sample)
        self.update_line_numbers()
        self.highlight_code()
        self.clear_outputs()
        self.status.config(text="Sample loaded")
    def set_text(self, widget: tk.Text, text: str):
        widget.config(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", text.rstrip() + ("\n" if text else ""))
        widget.config(state="disabled")
    def clear_outputs(self):
        self.stage_outputs = {
            "Tokens": "",
            "Syntax AST": "",
            "Parse Tree": "",
            "Semantic": "",
            "Intermediate Code": "",
            "Machine Code": "",
            "Memory": "",
        }
        self.set_text(self.stage_view, "")
        self.set_text(self.final_view, "")
        self.set_text(self.error_view, "")
        if hasattr(self, "tree_view"):
            for item in self.tree_view.get_children():
                self.tree_view.delete(item)
    def show_selected_stage(self):
        stage = self.stage_box.get()
        if stage == "Parse Tree":
            self.stage_view.pack_forget()
            self.tree_view.pack(fill="both", expand=True)
        else:
            self.tree_view.pack_forget()
            self.stage_view.pack(fill="both", expand=True)
            self.set_text(self.stage_view, self.stage_outputs.get(stage, ""))
    def get_input(self, prompt: str) -> str:
        value = simpledialog.askstring("Bro jiggesh kortese", prompt or "Input:")
        return "" if value is None else value
    # Runs the whole compiler pipeline and updates the GUI.
    def run_code(self):
        self.clear_outputs()
        source = self.editor.get("1.0", "end-1c")
        # 1) Lexical Analysis: source code -> tokens
        try:
            tokens = lex(source)
            self.stage_outputs["Tokens"] = show_tokens(tokens)
        except Exception as error:
            self.show_error("Lexical Error", error)
            return

        # 2) Syntax Analysis: tokens -> AST and parse tree
        try:
            ast = Parser(tokens).parse()
            self.stage_outputs["Syntax AST"] = show_ast(ast)
            self.stage_outputs["Parse Tree"] = tree_text(ast)
            for item in self.tree_view.get_children():
                self.tree_view.delete(item)
            fill_tree(self.tree_view, "", ast)
        except Exception as error:
            self.show_error("Syntax Error", error)
            return
        # 3) Semantic Analysis: type checking and symbol table
        symbols, semantic_errors = semantic_analysis(ast)
        self.stage_outputs["Semantic"] = show_semantic(symbols, semantic_errors)

        # 4) Intermediate Code: AST -> TAC
        tac = make_tac(ast)
        self.stage_outputs["Intermediate Code"] = show_code(tac)

        # 5) Machine Code: TAC -> Stack VM instructions
        machine = make_machine_code(tac)
        self.stage_outputs["Machine Code"] = show_code(machine)

        # 6) Execution: run the machine code in the VM
        output, runtime_error, memory = run_machine(machine, self.get_input)
        self.stage_outputs["Memory"] = show_memory(memory)
        self.stage_outputs["Semantic"] = show_semantic(symbols, semantic_errors, memory)
        self.set_text(self.final_view, output or "<no output>")
        errors = []
        errors += [f"[Semantic] {error}" for error in semantic_errors]
        if runtime_error:
            errors.append(f"[Runtime] {runtime_error}")
        self.set_text(self.error_view, "\n".join(errors) if errors else "<no errors>")
        self.show_selected_stage()
        self.status.config(text="Run complete | Lexer ✓ Parser ✓ Semantic ✓ TAC ✓ Machine ✓")
    def show_error(self, title: str, error: Exception):
        self.set_text(self.error_view, f"[{title}] {error}")
        self.status.config(text=title)
        messagebox.showerror(title, str(error))
if __name__ == "__main__":
    app = BroLangApp()
    app.mainloop()
