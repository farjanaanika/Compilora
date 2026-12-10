
class SemanticError(Exception):
    pass


class SemanticAnalyzer:

    NUMERIC_TYPES = {
        "byte": 1,
        "short": 2,
        "int": 3,
        "long": 4,
        "float": 5,
        "double": 6
    }

    def __init__(self):
        self.scopes = [{}]
        self.functions = {}
        self.current_return_type = None

    def analyze(self, ast):
        self.scopes = [{}]
        self.functions = {}

        if ast.type != "Program":
            raise SemanticError("Invalid program.")

        for function in ast.children:
            if function.type != "Function":
                continue

            name = function.value["name"]

            if name in self.functions:
                raise SemanticError(
                    f"Function '{name}' is already declared."
                )

            parameters = [
                child.value
                for child in function.children
                if child.type == "Parameter"
            ]

            self.functions[name] = {
                "return_type": function.value["return_type"],
                "parameters": parameters
            }

        for function in ast.children:
            if function.type == "Function":
                self.analyze_function(function)

        return True

    def analyze_function(self, function):
        self.scopes.append({})
        self.current_return_type = function.value["return_type"]

        for child in function.children:
            if child.type == "Parameter":
                name = child.children[0].value
                self.declare_variable(name, child.value)

            elif child.type == "Block":
                for statement in child.children:
                    self.analyze_statement(statement)

        self.scopes.pop()

    def declare_variable(self, name, data_type):
        current_scope = self.scopes[-1]

        if name in current_scope:
            raise SemanticError(
                f"Variable '{name}' is already declared."
            )

        current_scope[name] = data_type

    def find_variable(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]

        raise SemanticError(
            f"Variable '{name}' is not declared."
        )

    def is_numeric(self, data_type):
        return data_type in self.NUMERIC_TYPES

    def compatible(self, target, source, expression=None):
        if source is None:
            return True

        if target == source:
            return True

        if self.is_numeric(target) and self.is_numeric(source):
            if self.NUMERIC_TYPES[source] <= self.NUMERIC_TYPES[target]:
                return True

            if (
                target == "float"
                and source == "double"
                and expression is not None
                and expression.type == "Literal"
                and "." in str(expression.value)
            ):
                return True

        return False

    def analyze_expression(self, expression):

        if expression.type == "Literal":
            value = str(expression.value)

            if value in ("true", "false"):
                return "boolean"

            if value == "null":
                return "null"

            if value.startswith('"') and value.endswith('"'):
                return "String"

            if value.startswith("'") and value.endswith("'"):
                return "char"

            if any(char in value for char in ".eE"):
                return "double"

            return "int"

        if expression.type == "Identifier":
            name = expression.value

            if name.endswith(".length"):
                array_name = name[:-7]
                array_type = self.find_variable(array_name)

                if not array_type.endswith("[]"):
                    raise SemanticError(
                        f"'{array_name}' is not an array."
                    )

                return "int"

            return self.find_variable(name)

        if expression.type == "ArrayAccess":
            array_type = self.analyze_expression(
                expression.children[0]
            )

            index_type = self.analyze_expression(
                expression.children[1]
            )

            if not array_type.endswith("[]"):
                raise SemanticError(
                    "Array access requires an array variable."
                )

            if not self.is_numeric(index_type):
                raise SemanticError(
                    "Array index must be numeric."
                )

            return array_type[:-2]

        if expression.type == "ArrayInitializer":
            return None

        if expression.type == "FunctionCall":
            name = expression.value

            if name in (
                "System.out.println",
                "System.out.print"
            ):
                for argument in expression.children:
                    self.analyze_expression(argument)

                return "void"

            if name == "input":
                return None

            if name not in self.functions:
                raise SemanticError(
                    f"Function '{name}' is not declared."
                )

            function = self.functions[name]
            parameters = function["parameters"]

            if len(expression.children) != len(parameters):
                raise SemanticError(
                    f"Function '{name}' expects "
                    f"{len(parameters)} arguments."
                )

            for argument, expected_type in zip(
                expression.children, parameters
            ):
                actual_type = self.analyze_expression(argument)

                if not self.compatible(
                    expected_type, actual_type, argument
                ):
                    raise SemanticError(
                        f"Invalid argument type in function '{name}'."
                    )

            return function["return_type"]

        if expression.type == "UnaryOperation":
            operand = self.analyze_expression(
                expression.children[0]
            )

            if expression.value == "!":
                if operand != "boolean":
                    raise SemanticError(
                        "Logical NOT requires a boolean operand."
                    )
                return "boolean"

            if expression.value in ("++", "--"):
                if not self.is_numeric(operand):
                    raise SemanticError(
                        "Increment and decrement require numeric operands."
                    )
                return operand

            return operand

        if expression.type == "BinaryOperation":
            operator = expression.value
            left_node = expression.children[0]
            right_node = expression.children[1]

            left = self.analyze_expression(left_node)
            right = self.analyze_expression(right_node)

            if operator == "=":
                if left_node.type not in (
                    "Identifier", "ArrayAccess"
                ):
                    raise SemanticError(
                        "Assignment target must be a variable or array element."
                    )

                if not self.compatible(left, right, right_node):
                    raise SemanticError(
                        f"Type mismatch: cannot assign '{right}' to '{left}'."
                    )

                return left

            if operator in ("&&", "||"):
                if left != "boolean" or right != "boolean":
                    raise SemanticError(
                        f"Operator '{operator}' requires boolean operands."
                    )
                return "boolean"

            if operator in ("==", "!="):
                if (
                    left == right
                    or (
                        self.is_numeric(left)
                        and self.is_numeric(right)
                    )
                ):
                    return "boolean"

                raise SemanticError(
                    f"Incompatible types '{left}' and '{right}'."
                )

            if operator in ("<", ">", "<=", ">="):
                if (
                    self.is_numeric(left)
                    and self.is_numeric(right)
                ):
                    return "boolean"

                raise SemanticError(
                    f"Operator '{operator}' requires numeric operands."
                )

            if operator in ("+", "-", "*", "/", "%"):
                if operator == "+" and (
                    left == "String" or right == "String"
                ):
                    return "String"

                if self.is_numeric(left) and self.is_numeric(right):
                    return max(
                        (left, right),
                        key=lambda item: self.NUMERIC_TYPES[item]
                    )

                raise SemanticError(
                    f"Invalid operands for '{operator}': "
                    f"'{left}' and '{right}'."
                )

        return None

    def analyze_statement(self, statement):
        kind = statement.type

        if kind == "VariableDeclaration":
            name = statement.children[0].value
            declared_type = statement.value

            self.declare_variable(name, declared_type)

            if len(statement.children) > 1:
                expression = statement.children[1]

                if expression.type == "ArrayInitializer":
                    if not declared_type.endswith("[]"):
                        raise SemanticError(
                            "Array initializer requires an array variable."
                        )

                    element_type = declared_type[:-2]

                    for element in expression.children:
                        actual_type = self.analyze_expression(element)

                        if not self.compatible(
                            element_type, actual_type, element
                        ):
                            raise SemanticError(
                                "Invalid array element type."
                            )

                else:
                    actual_type = self.analyze_expression(expression)

                    if not self.compatible(
                        declared_type, actual_type, expression
                    ):
                        raise SemanticError(
                            f"Type mismatch: cannot initialize "
                            f"'{declared_type}' with '{actual_type}'."
                        )

        elif kind == "Return":
            if statement.children:
                expression = statement.children[0]
                actual_type = self.analyze_expression(expression)

                if not self.compatible(
                    self.current_return_type,
                    actual_type,
                    expression
                ):
                    raise SemanticError(
                        "Return type mismatch."
                    )

            elif self.current_return_type != "void":
                raise SemanticError("Missing return value.")

        elif kind == "ExpressionStatement":
            self.analyze_expression(statement.children[0])

        elif kind in ("If", "While"):
            condition_type = self.analyze_expression(
                statement.children[0]
            )

            if condition_type != "boolean":
                raise SemanticError(
                    f"{kind} condition must be boolean."
                )

            self.analyze_block(statement.children[1])

            if kind == "If" and len(statement.children) > 2:
                self.analyze_block(statement.children[2])

        elif kind == "DoWhile":
            self.analyze_block(statement.children[0])

            condition_type = self.analyze_expression(
                statement.children[1]
            )

            if condition_type != "boolean":
                raise SemanticError(
                    "Do-while condition must be boolean."
                )

        elif kind == "For":
            self.scopes.append({})

            self.analyze_statement(statement.children[0])

            condition_type = self.analyze_expression(
                statement.children[1]
            )

            if condition_type != "boolean":
                raise SemanticError(
                    "For-loop condition must be boolean."
                )

            self.analyze_expression(statement.children[2])
            self.analyze_block(statement.children[3])

            self.scopes.pop()

        elif kind == "Block":
            self.analyze_block(statement)

    def analyze_block(self, block):
        self.scopes.append({})

        for statement in block.children:
            self.analyze_statement(statement)

        self.scopes.pop()
