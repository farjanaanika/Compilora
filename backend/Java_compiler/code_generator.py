
class CodeGenerator:

    def __init__(self):
        self.variable_types = {}
        self.uses_input = False

    def generate(self, ast, output_file="GeneratedProgram.java"):
        self.variable_types = {}
        self.uses_input = self.check_input(ast)

        java_code = []

        if self.uses_input:
            java_code.append("import java.util.Scanner;")

        java_code.append("public class GeneratedProgram {")

        if self.uses_input:
            java_code.append(
                "    static Scanner scanner = new Scanner(System.in);"
            )

        for function in ast.children:
            function_name = function.value["name"]
            return_type = function.value["return_type"]

            if function_name == "main":
                java_code.append(
                    "    public static void main(String[] args) {"
                )
            else:
                parameters = []

                for child in function.children:
                    if child.type == "Parameter":
                        name = child.children[0].value
                        self.variable_types[name] = child.value
                        parameters.append(
                            f"{child.value} {name}"
                        )

                java_code.append(
                    f"    public static {return_type} "
                    f"{function_name}({', '.join(parameters)}) {{"
                )

            for child in function.children:
                if child.type == "Block":
                    self.generate_block(
                        child, java_code, function_name
                    )

            java_code.append("    }")

        java_code.append("}")

        with open(output_file, "w", encoding="utf-8") as file:
            file.write("\n".join(java_code))

        return output_file

    # --------------------------------
    # INPUT DETECTION
    # --------------------------------

    def check_input(self, node):
        if node.type == "FunctionCall" and node.value == "input":
            return True

        for child in node.children:
            if self.check_input(child):
                return True

        return False

    # --------------------------------
    # INPUT EXPRESSION
    # --------------------------------

    def input_expression(self, data_type):
        methods = {
            "int": "nextInt()",
            "float": "nextFloat()",
            "double": "nextDouble()",
            "long": "nextLong()",
            "short": "nextShort()",
            "byte": "nextByte()",
            "boolean": "nextBoolean()",
            "String": "next()",
            "char": "next().charAt(0)"
        }

        method = methods.get(data_type)

        if method is None:
            raise ValueError(
                f"Unsupported input type: {data_type}"
            )

        return f"scanner.{method}"

    # --------------------------------
    # TYPED EXPRESSIONS
    # --------------------------------

    def generate_typed_expression(self, expression, data_type):

        if (
            expression.type == "FunctionCall"
            and expression.value == "input"
        ):
            return self.input_expression(data_type)

        value = self.generate_expression(expression)

        if data_type == "float":
            return f"(float) ({value})"

        return value

    # --------------------------------
    # BLOCK GENERATION
    # --------------------------------

    def generate_block(self, block, java_code, function_name):

        for statement in block.children:
            kind = statement.type

            # VARIABLE DECLARATION

            if kind == "VariableDeclaration":

                data_type = statement.value
                name = statement.children[0].value

                self.variable_types[name] = data_type

                if len(statement.children) > 1:

                    expression = statement.children[1]

                    value = self.generate_typed_expression(
                        expression,
                        data_type
                    )

                    java_code.append(
                        f"        {data_type} {name} = {value};"
                    )

                else:
                    java_code.append(
                        f"        {data_type} {name};"
                    )

            # EXPRESSION STATEMENT

            elif kind == "ExpressionStatement":

                expression = self.generate_expression(
                    statement.children[0]
                )

                java_code.append(
                    f"        {expression};"
                )

            # RETURN

            elif kind == "Return":

                if statement.children:

                    value = self.generate_expression(
                        statement.children[0]
                    )

                    if function_name == "main":
                        java_code.append(
                            f"        System.out.println({value});"
                        )
                    else:
                        java_code.append(
                            f"        return {value};"
                        )

                else:
                    java_code.append("        return;")

            # BREAK

            elif kind == "Break":
                java_code.append("        break;")

            # CONTINUE

            elif kind == "Continue":
                java_code.append("        continue;")

            # IF / ELSE

            elif kind == "If":

                condition = self.generate_expression(
                    statement.children[0]
                )

                java_code.append(
                    f"        if ({condition}) {{"
                )

                self.generate_block(
                    statement.children[1],
                    java_code,
                    function_name
                )

                java_code.append("        }")

                if len(statement.children) > 2:

                    java_code.append("        else {")

                    self.generate_block(
                        statement.children[2],
                        java_code,
                        function_name
                    )

                    java_code.append("        }")

            # WHILE

            elif kind == "While":

                condition = self.generate_expression(
                    statement.children[0]
                )

                java_code.append(
                    f"        while ({condition}) {{"
                )

                self.generate_block(
                    statement.children[1],
                    java_code,
                    function_name
                )

                java_code.append("        }")

            # DO WHILE

            elif kind == "DoWhile":

                java_code.append("        do {")

                self.generate_block(
                    statement.children[0],
                    java_code,
                    function_name
                )

                condition = self.generate_expression(
                    statement.children[1]
                )

                java_code.append(
                    f"        }} while ({condition});"
                )

            # FOR LOOP

            elif kind == "For":

                initializer = statement.children[0]

                if initializer.type == "VariableDeclaration":

                    name = initializer.children[0].value
                    data_type = initializer.value

                    self.variable_types[name] = data_type

                    if len(initializer.children) > 1:

                        initial_value = self.generate_typed_expression(
                            initializer.children[1],
                            data_type
                        )

                        initializer_code = (
                            f"{data_type} {name} = {initial_value}"
                        )

                    else:
                        initializer_code = f"{data_type} {name}"

                elif initializer.type == "ExpressionStatement":

                    initializer_code = self.generate_expression(
                        initializer.children[0]
                    )

                else:
                    initializer_code = self.generate_expression(
                        initializer
                    )

                condition = self.generate_expression(
                    statement.children[1]
                )

                update = self.generate_expression(
                    statement.children[2]
                )

                java_code.append(
                    f"        for ({initializer_code}; "
                    f"{condition}; {update}) {{"
                )

                self.generate_block(
                    statement.children[3],
                    java_code,
                    function_name
                )

                java_code.append("        }")

            # NESTED BLOCK

            elif kind == "Block":

                java_code.append("        {")

                self.generate_block(
                    statement,
                    java_code,
                    function_name
                )

                java_code.append("        }")

    # --------------------------------
    # EXPRESSION GENERATION
    # --------------------------------

    def generate_expression(self, expression):

        # LITERALS

        if expression.type == "Literal":
            return str(expression.value)

        # IDENTIFIERS

        if expression.type == "Identifier":
            return expression.value

        # ARRAY INITIALIZER

        if expression.type == "ArrayInitializer":

            elements = [
                self.generate_expression(element)
                for element in expression.children
            ]

            return "{ " + ", ".join(elements) + " }"

        # ARRAY ACCESS

        if expression.type == "ArrayAccess":

            array_name = self.generate_expression(
                expression.children[0]
            )

            index = self.generate_expression(
                expression.children[1]
            )

            return f"{array_name}[{index}]"

        # FUNCTION CALL

        if expression.type == "FunctionCall":

            if expression.value == "input":
                return "scanner.nextInt()"

            arguments = [
                self.generate_expression(argument)
                for argument in expression.children
            ]

            return (
                f"{expression.value}({', '.join(arguments)})"
            )

        # BINARY OPERATIONS

        if expression.type == "BinaryOperation":

            left_node = expression.children[0]
            right_node = expression.children[1]

            left = self.generate_expression(left_node)
            right = self.generate_expression(right_node)

            operator = expression.value

            if operator == "=":

                if (
                    right_node.type == "FunctionCall"
                    and right_node.value == "input"
                ):

                    data_type = self.variable_types.get(left, "int")

                    return (
                        f"{left} = "
                        f"{self.input_expression(data_type)}"
                    )

                # Array element assignments and normal assignments
                data_type = self.variable_types.get(left)

                if data_type == "float" and left_node.type == "Identifier":
                    return f"{left} = (float) ({right})"

                return f"{left} = {right}"

            return f"({left} {operator} {right})"

        # UNARY OPERATIONS

        if expression.type == "UnaryOperation":

            name = self.generate_expression(
                expression.children[0]
            )

            if expression.value == "!":
                return f"!({name})"

            return f"{name}{expression.value}"

        return ""
