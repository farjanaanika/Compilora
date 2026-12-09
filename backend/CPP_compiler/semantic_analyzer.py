
class SemanticError(Exception):
    pass


class SemanticAnalyzer:

    def __init__(self):
        self.loop_depth = 0
        self.scopes = [{}]
        self.functions = {}

    def analyze(self, ast):
        self.loop_depth = 0
        self.scopes = [{}]
        self.functions = {}

        # Register functions first
        for statement in ast["body"]:
            if statement["type"] == "Function":
                name = statement["name"]

                if name in self.functions:
                    raise SemanticError(
                        f"Function '{name}' is already declared."
                    )

                self.functions[name] = {
                    "return_type": statement["return_type"],
                    "parameters": statement["parameters"]
                }

        for statement in ast["body"]:
            if statement["type"] == "Function":
                self.analyze_function(statement)

        return True

    def analyze_function(self, function):
        self.scopes.append({})

        for parameter in function["parameters"]:
            self.declare_variable(
                parameter["name"],
                parameter["data_type"]
            )

        for statement in function["body"]:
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

    def get_expression_type(self, expression):

        if expression is None:
            return "void"

        if isinstance(expression, dict):

            if expression.get("type") == "Endl":
                return "void"

            if expression.get("type") == "BinaryExpression":
                left_type = self.get_expression_type(
                    expression["left"]
                )
                right_type = self.get_expression_type(
                    expression["right"]
                )

                operator = expression["operator"]

                if operator in ("+", "-", "*", "/", "%"):
                    numeric = {"int", "float", "double"}

                    if left_type not in numeric or right_type not in numeric:
                        raise SemanticError(
                            f"Operator '{operator}' requires numeric operands."
                        )

                    if operator == "%" and (
                        left_type != "int" or right_type != "int"
                    ):
                        raise SemanticError(
                            "Operator '%' requires integer operands."
                        )

                    if "double" in (left_type, right_type):
                        return "double"

                    if "float" in (left_type, right_type):
                        return "float"

                    return "int"

                if operator in (
                    "==", "!=", "<", ">", "<=", ">=",
                    "&&", "||"
                ):
                    return "bool"

            if expression.get("type") == "FunctionCall":
                return self.analyze_function_call(expression)

            if expression.get("type") == "ArrayAccess":
                array_type = self.find_variable(
                    expression["name"]
                )

                index_type = self.get_expression_type(
                    expression["index"]
                )

                if index_type != "int":
                    raise SemanticError(
                        "Array index must be an integer."
                    )

                if (
                    not isinstance(array_type, dict)
                    or not array_type.get("is_array")
                ):
                    raise SemanticError(
                        f"Variable '{expression['name']}' is not an array."
                    )

                return array_type["data_type"]

            return "unknown"

        if not isinstance(expression, str):
            return "unknown"

        if expression.startswith('"') and expression.endswith('"'):
            return "string"

        if expression.startswith("'") and expression.endswith("'"):
            return "char"

        if expression in ("true", "false"):
            return "bool"

        if expression.isdigit():
            return "int"

        try:
            float(expression)
            return "double" if "." in expression else "int"
        except ValueError:
            return self.find_variable(expression)

    def check_type(self, expected, actual, context):
        if expected == actual:
            return

        # Allow safe numeric widening
        numeric = {"int", "float", "double"}
        allowed = {
            "int": {"int"},
            "float": {"int", "float"},
            "double": {"int", "float", "double"}
        }

        if expected in numeric and actual in allowed[expected]:
            return

        raise SemanticError(
            f"Type mismatch in {context}: "
            f"expected '{expected}', but got '{actual}'."
        )

    def analyze_function_call(self, expression):
        name = expression["name"]

        if name not in self.functions:
            raise SemanticError(
                f"Function '{name}' is not declared."
            )

        function = self.functions[name]
        parameters = function["parameters"]
        arguments = expression["arguments"]

        if len(arguments) != len(parameters):
            raise SemanticError(
                f"Function '{name}' expects {len(parameters)} arguments, "
                f"but got {len(arguments)}."
            )

        for argument, parameter in zip(arguments, parameters):
            actual = self.get_expression_type(argument)

            self.check_type(
                parameter["data_type"],
                actual,
                f"argument of function '{name}'"
            )

        return function["return_type"]

    def analyze_expression(self, expression):
        self.get_expression_type(expression)

    def analyze_statement(self, statement):
        statement_type = statement["type"]


        if statement_type == "Declaration":
            actual = self.get_expression_type(statement["value"])

            if statement["value"] is not None:
                self.check_type(
                    statement["data_type"],
                    actual,
                    f"initialization of variable '{statement['name']}'"
                )

            self.declare_variable(
                statement["name"],
                statement["data_type"]
            )


 
        elif statement_type == "DeclarationList":
            for declaration in statement["declarations"]:
                self.analyze_statement(declaration)

        elif statement_type == "ArrayDeclaration":
            size = statement["size"]
            values = statement["values"]

            if size is not None:
                size_type = self.get_expression_type(size)

                if size_type != "int":
                    raise SemanticError(
                        "Array size must be an integer."
                    )

                try:
                    array_size = int(size)
                except (ValueError, TypeError):
                    raise SemanticError(
                        "Array size must be a constant integer."
                    )

                if array_size <= 0:
                    raise SemanticError(
                        "Array size must be greater than zero."
                    )
            else:
                array_size = len(values)

            if values is not None and len(values) > array_size:
                raise SemanticError(
                    f"Too many initial values for array "
                    f"'{statement['name']}'."
                )

            for value in values or []:
                actual = self.get_expression_type(value)

                self.check_type(
                    statement["data_type"],
                    actual,
                    f"initialization of array '{statement['name']}'"
                )

            self.declare_variable(
                statement["name"],
                {
                    "is_array": True,
                    "data_type": statement["data_type"],
                    "size": array_size
                }
            )

        
        elif statement_type == "ArrayAssignment":
            array_type = self.find_variable(statement["name"])

            if (
                not isinstance(array_type, dict)
                or not array_type.get("is_array")
            ):
                raise SemanticError(
                    f"Variable '{statement['name']}' is not an array."
                )

            index_type = self.get_expression_type(
                statement["index"]
            )

            if index_type != "int":
                raise SemanticError(
                    "Array index must be an integer."
                )

            value_type = self.get_expression_type(
                statement["value"]
            )

            self.check_type(
                array_type["data_type"],
                value_type,
                f"assignment to array '{statement['name']}'"
            )

            try:
                index = int(statement["index"])
                if index < 0 or index >= array_type["size"]:
                    raise SemanticError(
                        f"Array index out of bounds for '{statement['name']}'."
                    )
            except (ValueError, TypeError):
                pass


        elif statement_type == "Assignment":
            expected = self.find_variable(statement["name"])
            actual = self.get_expression_type(statement["value"])

            self.check_type(
                expected,
                actual,
                f"assignment to variable '{statement['name']}'"
            )

        elif statement_type == "Output":
            for value in statement["values"]:
                self.analyze_expression(value)

        elif statement_type == "Input":
            for name in statement["variables"]:
                self.find_variable(name)

        elif statement_type == "Increment":
            data_type = self.find_variable(statement["name"])

            if data_type not in ("int", "float", "double"):
                raise SemanticError(
                    f"Cannot increment variable '{statement['name']}' "
                    f"of type '{data_type}'."
                )

        elif statement_type in ("Break", "Continue"):
            if self.loop_depth == 0:
                raise SemanticError(
                    f"'{statement_type.lower()}' statement used outside a loop."
                    )

        elif statement_type == "Return":
            self.analyze_expression(statement["value"])

        elif statement_type == "FunctionCall":
            self.analyze_function_call(statement)

        elif statement_type == "If":
            self.analyze_expression(statement["condition"])

            self.scopes.append({})
            for item in statement["body"]:
                self.analyze_statement(item)
            self.scopes.pop()

            self.scopes.append({})
            for item in statement["else_body"]:
                self.analyze_statement(item)
            self.scopes.pop()

        elif statement_type in ("While", "DoWhile"):
            self.analyze_expression(statement["condition"])

            self.scopes.append({})
            self.loop_depth += 1

            try:
                for item in statement["body"]:
                    self.analyze_statement(item)
            finally:
                self.loop_depth -= 1
                self.scopes.pop()

        elif statement_type == "For":
            self.scopes.append({})

            try:
                self.analyze_statement(statement["initializer"])
                self.analyze_expression(statement["condition"])

                update = statement["update"]
                data_type = self.find_variable(update["name"])

                if data_type not in ("int", "float", "double"):
                    raise SemanticError(
                        f"Invalid loop update for variable '{update['name']}'."
                    )

                if update["value"] is not None:
                    self.check_type(
                        data_type,
                        self.get_expression_type(update["value"]),
                        "for-loop update"
                    )

                self.loop_depth += 1

                try:
                    for item in statement["body"]:
                        self.analyze_statement(item)
                finally:
                    self.loop_depth -= 1
            finally:
                self.scopes.pop()