
class IntermediateCodeGenerator:

    def __init__(self):
        self.code = []
        self.temp_count = 0
        self.label_count = 0
        self.loop_stack = []

    def new_temp(self):
        self.temp_count += 1
        return f"t{self.temp_count}"

    def new_label(self):
        self.label_count += 1
        return f"L{self.label_count}"

    def generate(self, ast):
        self.code = []
        self.temp_count = 0
        self.label_count = 0
        self.loop_stack = []

        if ast.type == "Program":
            for function in ast.children:
                self.generate_function(function)

        return self.code

    def generate_function(self, function):
        self.code.append(f"FUNCTION {function.value['name']}")

        for child in function.children:
            if child.type == "Parameter":
                name = child.children[0].value
                self.code.append(f"PARAM {child.value} {name}")

            elif child.type == "Block":
                self.generate_block(child)

        self.code.append("END FUNCTION")

    def generate_block(self, block):
        for statement in block.children:
            self.generate_statement(statement)

    def generate_expression(self, expression):
        if expression.type == "Literal":
            return str(expression.value)

        if expression.type == "Identifier":
            return expression.value

        if expression.type == "UnaryOperation":
            name = self.generate_expression(expression.children[0])

            if expression.value == "!":
                return f"!({name})"

            if expression.value == "++":
                temp = self.new_temp()
                self.code.append(f"{temp} = {name} + 1")
                self.code.append(f"{name} = {temp}")
                return name

            if expression.value == "--":
                temp = self.new_temp()
                self.code.append(f"{temp} = {name} - 1")
                self.code.append(f"{name} = {temp}")
                return name

        if expression.type == "FunctionCall":
            arguments = []

            for argument in expression.children:
                arguments.append(self.generate_expression(argument))

            temp = self.new_temp()

            self.code.append(
                f"{temp} = CALL {expression.value}({', '.join(arguments)})"
            )

            return temp

        if expression.type == "BinaryOperation":
            left = self.generate_expression(expression.children[0])
            right = self.generate_expression(expression.children[1])

            if expression.value == "=":
                self.code.append(f"{left} = {right}")
                return left

            if expression.value in (
                "==", "!=", "<", ">", "<=", ">=", "&&", "||"
            ):
                return f"({left} {expression.value} {right})"

            temp = self.new_temp()

            self.code.append(
                f"{temp} = {left} {expression.value} {right}"
            )

            return temp

        return ""

    def generate_statement(self, statement):
        kind = statement.type

        if kind == "VariableDeclaration":
            name = statement.children[0].value

            self.code.append(f"DECLARE {statement.value} {name}")

            if len(statement.children) > 1:
                value = self.generate_expression(statement.children[1])
                self.code.append(f"{name} = {value}")

        elif kind == "ExpressionStatement":
            self.generate_expression(statement.children[0])

        elif kind == "Return":
            if statement.children:
                value = self.generate_expression(statement.children[0])
                self.code.append(f"RETURN {value}")
            else:
                self.code.append("RETURN")

        elif kind == "Break":
            if not self.loop_stack:
                raise ValueError("break statement outside a loop")

            self.code.append(
                f"GOTO {self.loop_stack[-1]['break']}"
            )

        elif kind == "Continue":
            if not self.loop_stack:
                raise ValueError("continue statement outside a loop")

            self.code.append(
                f"GOTO {self.loop_stack[-1]['continue']}"
            )

        elif kind == "If":
            condition = self.generate_expression(statement.children[0])
            false_label = self.new_label()

            self.code.append(f"IF_FALSE {condition} GOTO {false_label}")

            self.generate_block(statement.children[1])

            if len(statement.children) > 2:
                end_label = self.new_label()

                self.code.append(f"GOTO {end_label}")
                self.code.append(f"LABEL {false_label}")

                self.generate_block(statement.children[2])

                self.code.append(f"LABEL {end_label}")
            else:
                self.code.append(f"LABEL {false_label}")

        elif kind == "While":
            start_label = self.new_label()
            end_label = self.new_label()

            self.code.append(f"LABEL {start_label}")

            condition = self.generate_expression(statement.children[0])
            self.code.append(f"IF_FALSE {condition} GOTO {end_label}")

            self.loop_stack.append({
                "break": end_label,
                "continue": start_label
            })

            self.generate_block(statement.children[1])

            self.loop_stack.pop()

            self.code.append(f"GOTO {start_label}")
            self.code.append(f"LABEL {end_label}")

        elif kind == "DoWhile":
            start_label = self.new_label()
            condition_label = self.new_label()
            end_label = self.new_label()

            self.code.append(f"LABEL {start_label}")

            self.loop_stack.append({
                "break": end_label,
                "continue": condition_label
            })

            self.generate_block(statement.children[0])

            self.loop_stack.pop()

            self.code.append(f"LABEL {condition_label}")

            condition = self.generate_expression(statement.children[1])
            self.code.append(f"IF_FALSE {condition} GOTO {end_label}")

            self.code.append(f"GOTO {start_label}")
            self.code.append(f"LABEL {end_label}")

        elif kind == "For":
            initializer = statement.children[0]

            if initializer.type == "VariableDeclaration":
                self.generate_statement(initializer)
            elif initializer.type == "ExpressionStatement":
                self.generate_expression(initializer.children[0])
            elif kind == "Block":
                 self.generate_block(statement)
            else:
                self.generate_expression(initializer)

            start_label = self.new_label()
            update_label = self.new_label()
            end_label = self.new_label()

            self.code.append(f"LABEL {start_label}")

            condition = self.generate_expression(statement.children[1])
            self.code.append(f"IF_FALSE {condition} GOTO {end_label}")

            self.loop_stack.append({
                "break": end_label,
                "continue": update_label
            })

            self.generate_block(statement.children[3])

            self.loop_stack.pop()

            self.code.append(f"LABEL {update_label}")
            self.generate_expression(statement.children[2])

            self.code.append(f"GOTO {start_label}")
            self.code.append(f"LABEL {end_label}")
