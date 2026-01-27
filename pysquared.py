from dataclasses import dataclass, field
from typing import List, Literal, Optional, Any, Dict

@dataclass
class Token:
    """Token info"""
    type: Literal["keyword", "identifier", "number", "string", "operator", "delimiter", "indent", "dedent"]
    value: str
    line: int
    col: int

@dataclass
class Node:
    """AST node info"""
    type: str  # "func_def", "if", "while", "return", "assign", "binop", "call", "number", "string", "identifier", "boolean"
    value: Any = None
    name: str = ""
    
    # For expressions
    left: Optional["Node"] = None
    right: Optional["Node"] = None
    operator: str = ""
    
    # For functions and control flow
    params: List[str] = field(default_factory=list)
    args: List["Node"] = field(default_factory=list)
    body: List["Node"] = field(default_factory=list)
    condition: Optional["Node"] = None
    else_body: List["Node"] = field(default_factory=list)
    
    line: int = 0
    col: int = 0

class ReturnException(Exception):
    """Exception to handle return statements"""
    def __init__(self, value):
        self.value = value

class PySquared:
    """PySquared class containing tokenizer, parser, and interpreter"""
    def __init__(self):
        self.keywords = { "if", "else", "while", "def", "return", "True", "False" }
        self.operators = { "+", "-", "*", "//", "==", "<", ">", "=" }
        self.delimiters = { "(", ")", ",", ":" }
    
    def tokenize(self, input_str: str) -> List[Token]:
        """Tokenize code string into a list of token objects iteratively"""

        # Output - list of tokens
        tokens = []
        # Variables to record current line num, used for errors
        current_line = 1
        column = 1
        # Track indentation
        indent_stack = [0]
        line_start = True
        current_indent = 0
        
        # Read tokens
        pointer = 0
        while pointer < len(input_str):
            char = input_str[pointer]
            
            # Handle new line
            if char == "\n":
                current_line += 1
                column = 1
                line_start = True
                current_indent = 0
                pointer += 1
                continue
            
            # Handle indentation at start of line
            if line_start and char == " ":
                current_indent += 1
                pointer += 1
                column += 1
                continue
            
            # Check for indent/dedent when we hit first non-whitespace
            if line_start and char not in [" ", "\n", "#"]:
                line_start = False
                
                if current_indent > indent_stack[-1]:
                    indent_stack.append(current_indent)
                    tokens.append(Token(type="indent", value="INDENT", line=current_line, col=column))
                elif current_indent < indent_stack[-1]:
                    # Check if current_indent matches ANY level in the stack
                    if current_indent not in indent_stack:
                        raise Exception(
                            f"IndentationError: unindent does not match any outer indentation level at line {current_line}"
                        )
                    
                    # Pop until we reach the matching level
                    while len(indent_stack) > 1 and current_indent < indent_stack[-1]:
                        indent_stack.pop()
                        tokens.append(Token(type="dedent", value="DEDENT", line=current_line, col=1))
            
            # Handle comments - consume until newline
            if char == "#":
                while pointer < len(input_str) and input_str[pointer] != "\n":
                    pointer += 1
                    column += 1
                continue
            
            # Handle strings - consume until closing quote
            if char in ["\"", "'"]:
                quote_type = char
                start = pointer + 1
                start_col = column
                pointer += 1
                column += 1
                
                while pointer < len(input_str):
                    if input_str[pointer] == quote_type:
                        # Count consecutive backslashes before the quote
                        num_backslashes = 0
                        check_pos = pointer - 1
                        while check_pos >= start and input_str[check_pos] == "\\":
                            num_backslashes += 1
                            check_pos -= 1
                        
                        # If even number of backslashes (including 0), quote is not escaped
                        if num_backslashes % 2 == 0:
                            # String complete
                            tokens.append(Token(
                                type="string",
                                value=input_str[start:pointer],
                                line=current_line,
                                col=start_col
                            ))
                            pointer += 1
                            column += 1
                            break
                    
                    pointer += 1
                    column += 1
                
                continue
            
            # Handle numbers - consume until not a digit
            if char.isdigit():
                start = pointer
                start_col = column
                
                while pointer < len(input_str) and input_str[pointer].isdigit():
                    pointer += 1
                    column += 1
                
                tokens.append(Token(
                    type="number",
                    value=input_str[start:pointer],
                    line=current_line,
                    col=start_col
                ))
                continue
            
            # Handle operators - check multi-character first, index from operators dict
            found_operator = False
            for op_len in [2, 1]:
                op = input_str[pointer:pointer+op_len]
                if op in self.operators:
                    tokens.append(Token(type="operator", value=op, line=current_line, col=column))
                    pointer += op_len
                    column += op_len
                    found_operator = True
                    break
            
            if found_operator:
                continue
            
            # Handle delimiters - check in delimiter dict
            if char in self.delimiters:
                tokens.append(Token(type="delimiter", value=char, line=current_line, col=column))
                pointer += 1
                column += 1
                continue
            
            # Handle identifiers and keywords - consume until not a valid identifier name
            if char.isalpha() or char == "_":
                start = pointer
                start_col = column
                
                while pointer < len(input_str):
                    c = input_str[pointer]
                    if c.isalnum() or c == "_":
                        pointer += 1
                        column += 1
                    else:
                        break
                
                value = input_str[start:pointer]
                token_type = "keyword" if value in self.keywords else "identifier"
                tokens.append(Token(type=token_type, value=value, line=current_line, col=start_col))
                continue
            
            # Skip whitespace
            if char in [" ", "\t"]:
                pointer += 1
                column += 1
                continue
            
            # Unknown character - errors
            raise Exception(
                f"Unexpected character \"{char}\" at line {current_line}, column {column}"
            )
        
        # Handle remaining dedents at end of file
        while len(indent_stack) > 1:
            indent_stack.pop()
            tokens.append(Token(type="dedent", value="DEDENT", line=current_line, col=column))

        return tokens

    def parse(self, tokens: List[Token]) -> List[Node]:
        """Parse tokens into AST"""
        self.tokens = tokens
        self.pos = 0
        
        statements = []
        while self.current():
            stmt = self.parse_statement()
            if stmt:
                statements.append(stmt)
        
        return statements
    
    def current(self) -> Optional[Token]:
        """Get current token"""
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None
    
    def peek(self, offset: int = 1) -> Optional[Token]:
        """Look ahead at next token(s)"""
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return None
    
    def advance(self) -> Optional[Token]:
        """Move to next token and return current"""
        token = self.current()
        self.pos += 1
        return token
    
    def expect(self, token_type: str, value: str = None) -> Token:
        """Consume a token, raise error if it doesn't match"""
        token = self.current()
        if not token:
            raise Exception(f"Unexpected end of file, expected {token_type}")
        if token.type != token_type:
            raise Exception(f"Expected {token_type} at line {token.line}, got {token.type}")
        if value is not None and token.value != value:
            raise Exception(f"Expected \"{value}\" at line {token.line}, got \"{token.value}\"")
        return self.advance()
    
    def parse_statement(self) -> Optional[Node]:
        """Parse a single statement"""
        token = self.current()
        
        if not token:
            return None
        
        # Skip dedent tokens at statement level
        if token.type == "dedent":
            self.advance()
            return None
        
        # Function definition
        if token.type == "keyword" and token.value == "def":
            return self.parse_function_def()
        
        # If statement
        if token.type == "keyword" and token.value == "if":
            return self.parse_if()
        
        # While loop
        if token.type == "keyword" and token.value == "while":
            return self.parse_while()
        
        # Return statement
        if token.type == "keyword" and token.value == "return":
            return self.parse_return()
        
        # Assignment or expression
        if token.type == "identifier":
            # Check if it's an assignment
            next_token = self.peek()
            if next_token and next_token.type == "operator" and next_token.value == "=":
                return self.parse_assignment()
            else:
                # Just an expression (like a function call)
                expr = self.parse_expression()
                return expr
        
        raise Exception(f"Unexpected token at line {token.line}: {token.value}")
    
    def parse_function_def(self) -> Node:
        """Parse function definition: def name(params): body"""
        def_token = self.expect("keyword", "def")
        name_token = self.expect("identifier")
        
        self.expect("delimiter", "(")
        
        # Parse parameters
        params = []
        while self.current() and self.current().value != ")":
            param = self.expect("identifier")
            params.append(param.value)
            
            if self.current() and self.current().value == ",":
                self.advance()
        
        self.expect("delimiter", ")")
        self.expect("delimiter", ":")
        self.expect("indent")
        
        # Parse body
        body = []
        while self.current() and self.current().type != "dedent":
            stmt = self.parse_statement()
            if stmt:
                body.append(stmt)
        
        self.expect("dedent")
        
        return Node(
            type="func_def",
            name=name_token.value,
            params=params,
            body=body,
            line=def_token.line,
            col=def_token.col
        )
    
    def parse_if(self) -> Node:
        """Parse if statement: if condition: body [else: body]"""
        if_token = self.expect("keyword", "if")
        condition = self.parse_expression()
        self.expect("delimiter", ":")
        self.expect("indent")
        
        # Parse if body
        body = []
        while self.current() and self.current().type != "dedent":
            stmt = self.parse_statement()
            if stmt:
                body.append(stmt)
        
        self.expect("dedent")
        
        # Parse else block
        else_body = []
        if self.current() and self.current().type == "keyword" and self.current().value == "else":
            self.advance()
            self.expect("delimiter", ":")
            self.expect("indent")
            
            while self.current() and self.current().type != "dedent":
                stmt = self.parse_statement()
                if stmt:
                    else_body.append(stmt)
            
            self.expect("dedent")
        
        return Node(
            type="if",
            condition=condition,
            body=body,
            else_body=else_body,
            line=if_token.line,
            col=if_token.col
        )
    
    def parse_while(self) -> Node:
        """Parse while loop: while condition: body"""
        while_token = self.expect("keyword", "while")
        condition = self.parse_expression()
        self.expect("delimiter", ":")
        self.expect("indent")
        
        # Parse body
        body = []
        while self.current() and self.current().type != "dedent":
            stmt = self.parse_statement()
            if stmt:
                body.append(stmt)
        
        self.expect("dedent")
        
        return Node(
            type="while",
            condition=condition,
            body=body,
            line=while_token.line,
            col=while_token.col
        )
    
    def parse_return(self) -> Node:
        """Parse return statement: return expression"""
        return_token = self.expect("keyword", "return")
        value = self.parse_expression()
        
        return Node(
            type="return",
            value=value,
            line=return_token.line,
            col=return_token.col
        )
    
    def parse_assignment(self) -> Node:
        """Parse assignment: name = expression"""
        name_token = self.expect("identifier")
        self.expect("operator", "=")
        value = self.parse_expression()
        
        return Node(
            type="assign",
            name=name_token.value,
            value=value,
            line=name_token.line,
            col=name_token.col
        )
    
    def parse_expression(self) -> Node:
        """Parse expression with operator precedence"""
        return self.parse_comparison()
    
    def parse_comparison(self) -> Node:
        """Parse comparison operators: ==, <, >"""
        left = self.parse_term()
        
        while self.current() and self.current().type == "operator" and self.current().value in ["==", "<", ">"]:
            op_token = self.advance()
            right = self.parse_term()
            left = Node(
                type="binop",
                left=left,
                operator=op_token.value,
                right=right,
                line=op_token.line,
                col=op_token.col
            )
        
        return left
    
    def parse_term(self) -> Node:
        """Parse addition and subtraction: +, -"""
        left = self.parse_factor()
        
        while self.current() and self.current().type == "operator" and self.current().value in ["+", "-"]:
            op_token = self.advance()
            right = self.parse_factor()
            left = Node(
                type="binop",
                left=left,
                operator=op_token.value,
                right=right,
                line=op_token.line,
                col=op_token.col
            )
        
        return left
    
    def parse_factor(self) -> Node:
        """Parse multiplication and division: *, //"""
        left = self.parse_primary()
        
        while self.current() and self.current().type == "operator" and self.current().value in ["*", "//"]:
            op_token = self.advance()
            right = self.parse_primary()
            left = Node(
                type="binop",
                left=left,
                operator=op_token.value,
                right=right,
                line=op_token.line,
                col=op_token.col
            )
        
        return left
    
    def parse_primary(self) -> Node:
        """Parse primary expressions: numbers, strings, identifiers, function calls, parentheses"""
        token = self.current()
        
        if not token:
            raise Exception("Unexpected end of file in expression")
        
        # Number
        if token.type == "number":
            self.advance()
            return Node(
                type="number",
                value=int(token.value),
                line=token.line,
                col=token.col
            )
        
        # String
        if token.type == "string":
            self.advance()
            return Node(
                type="string",
                value=token.value,
                line=token.line,
                col=token.col
            )
        
        # Boolean
        if token.type == "keyword" and token.value in ["True", "False"]:
            self.advance()
            return Node(
                type="boolean",
                value=(token.value == "True"),
                line=token.line,
                col=token.col
            )
        
        # Identifier or function call
        if token.type == "identifier":
            name = token.value
            self.advance()
            
            # Check for function call
            if self.current() and self.current().type == "delimiter" and self.current().value == "(":
                self.advance()  # consume (
                
                # Parse arguments
                args = []
                while self.current() and self.current().value != ")":
                    args.append(self.parse_expression())
                    
                    if self.current() and self.current().value == ",":
                        self.advance()
                
                self.expect("delimiter", ")")
                
                return Node(
                    type="call",
                    name=name,
                    args=args,
                    line=token.line,
                    col=token.col
                )
            else:
                # Just an identifier
                return Node(
                    type="identifier",
                    name=name,
                    line=token.line,
                    col=token.col
                )
        
        # Parenthesized expression
        if token.type == "delimiter" and token.value == "(":
            self.advance()
            expr = self.parse_expression()
            self.expect("delimiter", ")")
            return expr
        
        raise Exception(f"Unexpected token in expression at line {token.line}: {token.value}")

    def interpret(self, ast: List[Node]) -> None:
        """Interpret and execute the AST"""
        # Global environment for variables and functions
        globals = {}
        
        # Execute each statement
        for node in ast:
            self.execute(node, globals)
    
    def execute(self, node: Node, env: Dict[str, Any]) -> Any:
        """Execute a statement node"""
        
        # Function definition
        if node.type == "func_def":
            env[node.name] = node
            return None
        
        # Assignment
        if node.type == "assign":
            value = self.evaluate(node.value, env)
            env[node.name] = value
            return None
        
        # If statement
        if node.type == "if":
            condition = self.evaluate(node.condition, env)
            if condition:
                for stmt in node.body:
                    self.execute(stmt, env)
            else:
                for stmt in node.else_body:
                    self.execute(stmt, env)
            return None
        
        # While loop
        if node.type == "while":
            while self.evaluate(node.condition, env):
                for stmt in node.body:
                    self.execute(stmt, env)
            return None
        
        # Return statement
        if node.type == "return":
            value = self.evaluate(node.value, env)
            raise ReturnException(value)
        
        # Expression statement (like function call)
        if node.type == "call":
            return self.evaluate(node, env)
        
        raise Exception(f"Unknown statement type: {node.type}")
    
    def evaluate(self, node: Node, env: Dict[str, Any]) -> Any:
        """Evaluate an expression node and return its value"""
        
        # Number
        if node.type == "number":
            return node.value
        
        # String
        if node.type == "string":
            return node.value
        
        # Boolean
        if node.type == "boolean":
            return node.value
        
        # Identifier
        if node.type == "identifier":
            if node.name not in env:
                raise Exception(f"Undefined variable: {node.name} at line {node.line}")
            return env[node.name]
        
        # Binary operation
        if node.type == "binop":
            left = self.evaluate(node.left, env)
            right = self.evaluate(node.right, env)
            
            try:
                if node.operator == "+":
                    return left + right
                elif node.operator == "-":
                    return left - right
                elif node.operator == "*":
                    return left * right
                elif node.operator == "//":
                    if right == 0:
                        raise Exception(f"Division by zero at line {node.line}")
                    return left // right
                elif node.operator == "==":
                    return left == right
                elif node.operator == "<":
                    return left < right
                elif node.operator == ">":
                    return left > right
            except TypeError:
                raise Exception(f"Type mismatch for operator {node.operator} at line {node.line}")
        
        # Function call
        if node.type == "call":
            # Built-in print function
            if node.name == "print":
                if len(node.args) == 0:
                    print()
                else:
                    values = [self.evaluate(arg, env) for arg in node.args]
                    print(*values)
                return None
            
            # User-defined function
            if node.name not in env:
                raise Exception(f"Undefined function: {node.name} at line {node.line}")
            
            # Check if identifier is not a function
            func = env[node.name]

            if not func.type == "func_def":
                raise Exception(f"Cannot call {node.name}: not a function at line {node.line}")
            
            # Check argument count
            if len(node.args) != len(func.params):
                raise Exception(f"Function {node.name} expects {len(func.params)} arguments, got {len(node.args)} at line {node.line}")
            
            # Create new environment for function
            local_env = env.copy()
            
            # Bind arguments to parameters
            for param, arg in zip(func.params, node.args):
                local_env[param] = self.evaluate(arg, env)
            
            # Execute function body
            try:
                for stmt in func.body:
                    self.execute(stmt, local_env)
                # If no return statement, return None
                return None
            except ReturnException as ret:
                return ret.value
        
        raise Exception(f"Unknown expression type: {node.type}")

if __name__ == "__main__":
    import sys

    input_path = sys.argv[-1]

    with open(input_path, "r") as f:
        runtime = PySquared()
        tokens = runtime.tokenize(f.read())
        ast = runtime.parse(tokens)
        runtime.interpret(ast)
