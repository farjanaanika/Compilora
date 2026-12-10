
from dataclasses import dataclass, field


class ParserError(Exception):
    pass


@dataclass
class ASTNode:
    type: str
    value: object = None
    children: list = field(default_factory=list)


class Parser:

    DATA_TYPES = (
        "int", "float", "double", "char", "boolean",
        "String", "long", "short", "byte", "void"
    )

    def __init__(self, tokens, source=""):
        self.tokens = tokens
        self.source = source
        self.source_lines = source.splitlines()
        self.position = 0

    # --------------------------------
    # ERROR REPORTING
    # --------------------------------

    def syntax_error(self, message, token=None):

        if token is None:
            token = self.current()

        if token:
            line = token.line
            column = token.column

            source_line = (
                self.source_lines[line - 1]
                if 0 < line <= len(self.source_lines)
                else ""
            )

            pointer = " " * (column - 1) + "^"

            raise ParserError(
                f"GeneratedProgram.java:{line}:{column}: "
                f"error: {message}\n"
                f"{line:4} | {source_line}\n"
                f"     | {pointer}"
            )

        if self.tokens:
            last = self.tokens[-1]
            line = last.line
            column = last.column + len(last.value)

            source_line = (
                self.source_lines[line - 1]
                if 0 < line <= len(self.source_lines)
                else ""
            )

            pointer = " " * (column - 1) + "^"

            raise ParserError(
                f"GeneratedProgram.java:{line}:{column}: "
                f"error: {message}\n"
                f"{line:4} | {source_line}\n"
                f"     | {pointer}"
            )

        raise ParserError(message)

    # --------------------------------
    # TOKEN MANAGEMENT
    # --------------------------------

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
                self.syntax_error(
                    f"Expected '{value}' but found "
                    f"'{current.value}'",
                    current
                )

            self.syntax_error(
                f"Expected '{value}' but found end of file."
            )

        return token

    # --------------------------------
    # ARRAY HELPERS
    # --------------------------------

    def parse_array_dimensions(self):

        dimensions = 0

        while self.match("["):
            self.expect("]")
            dimensions += 1

        return dimensions

    def parse_array_initializer(self):

        self.expect("{")

        elements = []

        if self.value() != "}":

            while True:
                elements.append(
                    self.parse_expression()
                )

                if not self.match(","):
                    break

        self.expect("}")

        return ASTNode(
            "ArrayInitializer",
            children=elements
        )

    # --------------------------------
    # PROGRAM
    # --------------------------------

    def parse(self):

        self.match("public")
        self.expect("class")

        class_token = self.advance()

        if (
            not class_token
            or class_token.type != "IDENTIFIER"
        ):
            self.syntax_error(
                "Expected Java class name.",
                class_token
            )

        class_name = class_token.value

        self.expect("{")

        functions = []

        while self.current() and self.value() != "}":
            functions.append(self.parse_function())

        self.expect("}")

        if self.current():
            self.syntax_error(
                "Unexpected content after class."
            )

        return ASTNode(
            "Program",
            value=class_name,
            children=functions
        )

    # --------------------------------
    # FUNCTION
    # --------------------------------

    def parse_function(self):

        self.match("public")
        self.match("static")

        return_type = self.advance()

        if not return_type:
            self.syntax_error(
                "Expected method return type."
            )

        if return_type.value not in self.DATA_TYPES:
            self.syntax_error(
                "Invalid method return type.",
                return_type
            )

        name_token = self.advance()

        if (
            not name_token
            or name_token.type != "IDENTIFIER"
        ):
            self.syntax_error(
                "Expected method name.",
                name_token
            )

        name = name_token.value

        self.expect("(")

        parameters = []

        while self.current() and self.value() != ")":

            type_token = self.advance()

            if (
                not type_token
                or type_token.value not in self.DATA_TYPES[:-1]
            ):
                self.syntax_error(
                    "Expected parameter data type.",
                    type_token
                )

            data_type = type_token.value

            data_type += "[]" * self.parse_array_dimensions()

            param_token = self.advance()

            if (
                not param_token
                or param_token.type != "IDENTIFIER"
            ):
                self.syntax_error(
                    "Expected parameter name.",
                    param_token
                )

            data_type += "[]" * self.parse_array_dimensions()

            parameters.append(
                ASTNode(
                    "Parameter",
                    value=data_type,
                    children=[
                        ASTNode("Identifier", param_token.value)
                    ]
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
                "return_type": return_type.value
            },
            children=parameters + [
                ASTNode("Block", children=body)
            ]
        )

    # --------------------------------
    # BLOCK
    # --------------------------------

    def parse_block(self):

        statements = []

        while self.current() and self.value() != "}":
            statements.append(self.parse_statement())

        return statements

    # --------------------------------
    # STATEMENTS
    # --------------------------------

    def parse_statement(self):

        if self.match("break"):
            self.expect(";")
            return ASTNode("Break")

        if self.match("continue"):
            self.expect(";")
            return ASTNode("Continue")

        if self.value() in self.DATA_TYPES[:-1]:
            return self.parse_declaration()

        if self.match("return"):

            if self.match(";"):
                return ASTNode("Return")

            expression = self.parse_expression()

            self.expect(";")

            return ASTNode(
                "Return",
                children=[expression]
            )

        # IF / ELSE

        if self.match("if"):

            self.expect("(")

            condition = self.parse_expression()

            self.expect(")")
            self.expect("{")

            body = self.parse_block()

            self.expect("}")

            children = [
                condition,
                ASTNode("Block", children=body)
            ]

            if self.match("else"):

                self.expect("{")

                else_body = self.parse_block()

                self.expect("}")

                children.append(
                    ASTNode("Block", children=else_body)
                )

            return ASTNode("If", children=children)

        # WHILE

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

        # DO WHILE

        if self.match("do"):

            self.expect("{")

            body = self.parse_block()

            self.expect("}")

            self.expect("while")
            self.expect("(")

            condition = self.parse_expression()

            self.expect(")")
            self.expect(";")

            return ASTNode(
                "DoWhile",
                children=[
                    ASTNode("Block", children=body),
                    condition
                ]
            )

        # FOR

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

        # NESTED BLOCK

        if self.value() == "{":

            self.advance()

            body = self.parse_block()

            self.expect("}")

            return ASTNode("Block", children=body)

        # EXPRESSION

        expression = self.parse_expression()

        self.expect(";")

        return ASTNode(
            "ExpressionStatement",
            children=[expression]
        )

    # --------------------------------
    # FOR INITIALIZER
    # --------------------------------

    def parse_for_initializer(self):

        if self.value() in self.DATA_TYPES[:-1]:

            data_type = self.advance().value

            data_type += "[]" * self.parse_array_dimensions()

            name_token = self.advance()

            if (
                not name_token
                or name_token.type != "IDENTIFIER"
            ):
                self.syntax_error(
                    "Expected variable name.",
                    name_token
                )

            data_type += "[]" * self.parse_array_dimensions()

            children = [
                ASTNode("Identifier", name_token.value)
            ]

            if self.match("="):
                children.append(
                    self.parse_expression()
                )

            self.expect(";")

            return ASTNode(
                "VariableDeclaration",
                value=data_type,
                children=children
            )

        expression = self.parse_expression()

        self.expect(";")

        return ASTNode(
            "ExpressionStatement",
            children=[expression]
        )

    # --------------------------------
    # VARIABLE DECLARATION
    # --------------------------------

    def parse_declaration(self):

        data_type = self.advance().value

        data_type += "[]" * self.parse_array_dimensions()

        name_token = self.advance()

        if (
            not name_token
            or name_token.type != "IDENTIFIER"
        ):
            self.syntax_error(
                "Expected variable name.",
                name_token
            )

        data_type += "[]" * self.parse_array_dimensions()

        children = [
            ASTNode("Identifier", name_token.value)
        ]

        if self.match("="):

            if self.value() == "{":
                initializer = self.parse_array_initializer()
            else:
                initializer = self.parse_expression()

            children.append(initializer)

        self.expect(";")

        return ASTNode(
            "VariableDeclaration",
            value=data_type,
            children=children
        )

    # --------------------------------
    # EXPRESSIONS
    # --------------------------------

    def parse_expression(self, min_precedence=1):

        left = self.parse_primary()

        if self.value() in ("++", "--"):

            operator = self.advance().value

            left = ASTNode(
                "UnaryOperation",
                value=operator,
                children=[left]
            )

        precedence = {
            "=": 1,
            "||": 2,
            "&&": 3,
            "==": 4,
            "!=": 4,
            "<": 5,
            ">": 5,
            "<=": 5,
            ">=": 5,
            "+": 6,
            "-": 6,
            "*": 7,
            "/": 7,
            "%": 7
        }

        while self.value() in precedence:

            operator = self.value()

            current_precedence = precedence[operator]

            if current_precedence < min_precedence:
                break

            self.advance()

            next_precedence = current_precedence + (
                0 if operator == "=" else 1
            )

            right = self.parse_expression(next_precedence)

            left = ASTNode(
                "BinaryOperation",
                value=operator,
                children=[left, right]
            )

        return left

    # --------------------------------
    # PRIMARY EXPRESSIONS
    # --------------------------------

    def parse_primary(self):

        if self.value() == "!":

            self.advance()

            return ASTNode(
                "UnaryOperation",
                value="!",
                children=[self.parse_primary()]
            )

        token = self.advance()

        if not token:
            self.syntax_error("Expected expression.")

        if token.type in (
            "NUMBER",
            "STRING",
            "CHARACTER"
        ):
            return ASTNode("Literal", token.value)

        if token.value in ("true", "false", "null"):
            return ASTNode("Literal", token.value)

        if token.value == "(":

            expression = self.parse_expression()

            self.expect(")")

            return expression

        if (
            token.type == "IDENTIFIER"
            or token.value == "System"
        ):

            name = token.value

            while self.match("."):

                next_token = self.advance()

                if (
                    not next_token
                    or next_token.type != "IDENTIFIER"
                ):
                    self.syntax_error(
                        "Expected identifier after '.'.",
                        next_token
                    )

                name += "." + next_token.value

            if self.match("("):

                arguments = []

                while (
                    self.current()
                    and self.value() != ")"
                ):

                    arguments.append(
                        self.parse_expression()
                    )

                    if not self.match(","):
                        break

                self.expect(")")

                return ASTNode(
                    "FunctionCall",
                    value=name,
                    children=arguments
                )

            expression = ASTNode("Identifier", name)

            # Array indexing: numbers[i]
            while self.match("["):

                index = self.parse_expression()

                self.expect("]")

                expression = ASTNode(
                    "ArrayAccess",
                    children=[
                        expression,
                        index
                    ]
                )

            return expression

        self.syntax_error(
            f"Invalid expression near '{token.value}'.",
            token
        )
