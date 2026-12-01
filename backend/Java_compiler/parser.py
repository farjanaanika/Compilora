
from dataclasses import dataclass, field

from .lexer import Lexer, LexerError


class ParserError(Exception):
    pass


@dataclass
class ASTNode:
    type: str
    value: object = None
    children: list = field(default_factory=list)


class Parser:

    def __init__(self, tokens):
        self.tokens = tokens
        self.position = 0

    def current(self):
        if self.position < len(self.tokens):
            return self.tokens[self.position]
        return None

    def value(self):
        token = self.current()
        return token.value if token else None

    def advance(self):
        token = self.current()
        if token:
            self.position += 1
        return token

    def match(self, value):
        if self.value() == value:
            return self.advance()
        return None

    def expect(self, value):
        token = self.match(value)

        if token is None:
            current = self.current()

            if current:
                raise ParserError(
                    f"Expected '{value}' but found "
                    f"'{current.value}' at Line "
                    f"{current.line}, Column {current.column}"
                )

            raise ParserError(
                f"Expected '{value}' but found end of file."
            )

        return token

    def parse(self):
        functions = []

        while self.current():
            functions.append(self.parse_function())

        return ASTNode("Program", children=functions)

    def parse_function(self):
        return_type = self.advance().value
        name = self.advance().value

        self.expect("(")
        parameters = []

        while self.current() and self.value() != ")":
            data_type = self.advance().value
            param_name = self.advance().value

            parameters.append(
                ASTNode(
                    "Parameter",
                    value=data_type,
                    children=[ASTNode("Identifier", param_name)]
                )
            )

            if not self.match(","):
                break

        self.expect(")")
        self.expect("{")

        body = self.parse_block()
        self.expect("}")

        return ASTNode(
            "Function",
            value={
                "name": name,
                "return_type": return_type
            },
            children=parameters + [ASTNode("Block", children=body)]
        )

    def parse_block(self):
        statements = []

        while self.current() and self.value() != "}":
            statements.append(self.parse_statement())

        return statements

    def parse_statement(self):

        if self.value() in ("int", "float", "double", "char", "boolean"):
            return self.parse_declaration()

        if self.match("return"):
            expression = self.parse_expression()
            self.expect(";")
            return ASTNode("Return", children=[expression])

        if self.match("if"):
            self.expect("(")
            condition = self.parse_expression()
            self.expect(")")
            self.expect("{")

            body = self.parse_block()
            self.expect("}")

            children = [condition, ASTNode("Block", children=body)]

            if self.match("else"):
                self.expect("{")
                else_body = self.parse_block()
                self.expect("}")
                children.append(ASTNode("Block", children=else_body))

            return ASTNode("If", children=children)

        if self.match("while"):
            self.expect("(")
            condition = self.parse_expression()
            self.expect(")")
            self.expect("{")

            body = self.parse_block()
            self.expect("}")

            return ASTNode(
                "While",
                children=[
                    condition,
                    ASTNode("Block", children=body)
                ]
            )

        if self.match("for"):
            self.expect("(")
            initializer = self.parse_for_initializer()

            condition = self.parse_expression()
            self.expect(";")

            update = self.parse_expression()
            self.expect(")")

            self.expect("{")
            body = self.parse_block()
            self.expect("}")

            return ASTNode(
                "For",
                children=[
                    initializer,
                    condition,
                    update,
                    ASTNode("Block", children=body)
                ]
            )

        if self.value() == "{":
            self.advance()
            body = self.parse_block()
            self.expect("}")
            return ASTNode("Block", children=body)

        expression = self.parse_expression()
        self.expect(";")

        return ASTNode("ExpressionStatement", children=[expression])

    def parse_for_initializer(self):
        if self.value() in ("int", "float", "double", "char", "boolean"):
            data_type = self.advance().value
            name = self.advance().value
            children = [ASTNode("Identifier", name)]

            if self.match("="):
                children.append(self.parse_expression())

            self.expect(";")

            return ASTNode(
                "VariableDeclaration",
                value=data_type,
                children=children
            )

        expression = self.parse_expression()
        self.expect(";")
        return ASTNode("ExpressionStatement", children=[expression])

    def parse_declaration(self):
        data_type = self.advance().value
        name = self.advance().value

        children = [ASTNode("Identifier", name)]

        if self.match("="):
            children.append(self.parse_expression())

        self.expect(";")

        return ASTNode(
            "VariableDeclaration",
            value=data_type,
            children=children
        )


    def parse_expression(self):
        left = self.advance()

        if not left:
            raise ParserError("Expected expression.")

        if left.type in ("NUMBER", "STRING", "CHARACTER"):
            node = ASTNode("Literal", left.value)

        elif left.type == "IDENTIFIER":
            node = ASTNode("Identifier", left.value)

        else:
            raise ParserError(
                f"Invalid expression near '{left.value}'."
            )

        if self.value() in ("++", "--"):
            operator = self.advance().value

            return ASTNode(
                "UnaryOperation",
                value=operator,
                children=[node]
            )

        operators = (
            "=", "+", "-", "*", "/", "%",
            "==", "!=", "<", ">", "<=", ">=",
            "&&", "||"
        )

        if self.value() in operators:
            operator = self.advance().value
            right = self.parse_expression()

            return ASTNode(
                "BinaryOperation",
                value=operator,
                children=[node, right]
            )

        return node

    def parse_primary(self):
        token = self.advance()

        if not token:
            raise ParserError("Expected expression.")

        if token.type in ("NUMBER", "STRING", "CHARACTER"):
            return ASTNode("Literal", token.value)

        if token.type == "IDENTIFIER":

            if self.match("("):
                arguments = []

                while self.current() and self.value() != ")":
                    arguments.append(self.parse_expression())

                    if not self.match(","):
                        break

                self.expect(")")

                return ASTNode(
                    "FunctionCall",
                    value=token.value,
                    children=arguments
                )

            return ASTNode("Identifier", token.value)

        if token.value == "(":
            expression = self.parse_expression()
            self.expect(")")
            return expression

        raise ParserError(
            f"Invalid expression near '{token.value}'."
        )
