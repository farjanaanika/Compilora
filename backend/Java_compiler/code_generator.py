
class CodeGenerator:

    def generate(self, ast, output_file="GeneratedProgram.java"):

        java_code = [
            "public class GeneratedProgram {"
        ]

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
                        child,
                        java_code,
                        function_name
                    )

            java_code.append("    }")

        java_code.append("}")

        with open(output_file, "w") as file:
            file.write("\n".join(java_code))

        return output_file

    def generate_block(self, block, java_code, function_name):

        for statement in block.children:

            kind = statement.type

            if kind == "VariableDeclaration":

                data_type = statement.value
                name = statement.children[0].value

                if len(statement.children) > 1:
                    value = self.generate_expression(
                        statement.children[1]
                    )

                    java_code.append(
                        f"        {data_type} {name} = {value};"
                    )
                else:
                    java_code.append(
                        f"        {data_type} {name};"
                    )

            elif kind == "ExpressionStatement":

                expression = self.generate_expression(
                    statement.children[0]
                )

                java_code.append(
                    f"        {expression};"
                )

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


            elif kind == "For":

                initializer = statement.children[0]

                if initializer.type == "VariableDeclaration":
                    name = initializer.children[0].value
                    data_type = initializer.value

                    initial_value = self.generate_expression(
                        initializer.children[1]
                    )

                    initializer_code = (
                        f"{data_type} {name} = {initial_value}"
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


    def generate_expression(self, expression):

        if expression.type == "Literal":
            return str(expression.value)

        if expression.type == "Identifier":
            return expression.value

        if expression.type == "FunctionCall":

            arguments = [
                self.generate_expression(argument)
                for argument in expression.children
            ]

            return (
                f"{expression.value}({', '.join(arguments)})"
            )

        if expression.type == "BinaryOperation":

            left = self.generate_expression(
                expression.children[0]
            )

            right = self.generate_expression(
                expression.children[1]
            )

            return f"{left} {expression.value} {right}"

        if expression.type == "UnaryOperation":

            name = self.generate_expression(
                expression.children[0]
            )

            return f"{name}{expression.value}"

        return ""
