
class SemanticError(Exception):
    pass


class SemanticAnalyzer:

    def __init__(self):
        self.scopes = [{}]

    def analyze(self, ast):
        self.scopes = [{}]

        if ast.type != "Program":
            raise SemanticError("Invalid program.")

        for function in ast.children:
            if function.type == "Function":
                self.analyze_function(function)

        return True

    def analyze_function(self, function):
        self.scopes.append({})

        for child in function.children:
            if child.type == "Parameter":
                name = child.children[0].value
                data_type = child.value
                self.declare_variable(name, data_type)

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

    def analyze_expression(self, expression):
        if expression.type == "Identifier":
            self.find_variable(expression.value)

        elif expression.type == "BinaryOperation":
            for child in expression.children:
                self.analyze_expression(child)

        elif expression.type == "Literal":
            pass

    def analyze_statement(self, statement):
        kind = statement.type

        if kind == "VariableDeclaration":
            name = statement.children[0].value

            if len(statement.children) > 1:
                self.analyze_expression(statement.children[1])

            self.declare_variable(name, statement.value)

        elif kind == "Return":
            self.analyze_expression(statement.children[0])

        elif kind == "ExpressionStatement":
            self.analyze_expression(statement.children[0])

        elif kind in ("If", "While"):
            self.analyze_expression(statement.children[0])

            self.scopes.append({})

            for item in statement.children[1].children:
                self.analyze_statement(item)

            self.scopes.pop()

            if kind == "If" and len(statement.children) > 2:
                self.scopes.append({})

                for item in statement.children[2].children:
                    self.analyze_statement(item)

                self.scopes.pop()

        elif kind == "For":
            self.scopes.append({})

            self.analyze_statement(statement.children[0])
            self.analyze_expression(statement.children[1])
            self.analyze_expression(statement.children[2])

            for item in statement.children[3].children:
                self.analyze_statement(item)

            self.scopes.pop()
