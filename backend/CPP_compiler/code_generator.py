
import re


class CodeGeneratorError(Exception):
    pass


class CodeGenerator:

    def format_expression(self, expression):
        """
        Convert intermediate function calls into valid C++ calls.
        Example: CALL sumNumbers (5) -> sumNumbers(5)
        """

        expression = re.sub(
            r"\bCALL\s+([A-Za-z_]\w*)\s*\(",
            r"\1(",
            expression
        )

        expression = expression.replace(" (", "(")

        return expression

    def generate(self, instructions):
        output = [
            "#include <iostream>",
            "using namespace std;",
            ""
        ]

        label_positions = {}
        functions = {}
        current_function = None

        # Collect function parameters and labels.
        for index, instruction in enumerate(instructions):

            if instruction.startswith("FUNCTION "):
                parts = instruction.split()

                if len(parts) != 3:
                    raise CodeGeneratorError(
                        f"Invalid function: {instruction}"
                    )

                current_function = {
                    "return_type": parts[1],
                    "name": parts[2],
                    "parameters": []
                }

                functions[parts[2]] = current_function

            elif instruction.startswith("PARAM "):
                if current_function is None:
                    raise CodeGeneratorError(
                        "PARAM outside function."
                    )

                parts = instruction.split()

                if len(parts) != 3:
                    raise CodeGeneratorError(
                        f"Invalid parameter: {instruction}"
                    )

                current_function["parameters"].append(
                    f"{parts[1]} {parts[2]}"
                )

            elif instruction == "END FUNCTION":
                current_function = None

            elif instruction.startswith("LABEL "):
                label = instruction[6:]

                if label in label_positions:
                    raise CodeGeneratorError(
                        f"Duplicate label: {label}"
                    )

                label_positions[label] = index

        # Validate jump destinations.
        for instruction in instructions:

            if instruction.startswith("GOTO "):
                target = instruction[5:]

                if target not in label_positions:
                    raise CodeGeneratorError(
                        f"Undefined label: {target}"
                    )

            elif instruction.startswith("IF_FALSE "):
                try:
                    _, target = instruction[9:].rsplit(
                        " GOTO ", 1
                    )
                except ValueError:
                    raise CodeGeneratorError(
                        f"Invalid conditional jump: {instruction}"
                    )

                if target not in label_positions:
                    raise CodeGeneratorError(
                        f"Undefined label: {target}"
                    )

        # Generate C++ code.
        indent = 1
        function_open = False
        declarations = set()

        for instruction in instructions:

            if instruction.startswith("FUNCTION "):

                if function_open:
                    raise CodeGeneratorError(
                        "Nested function definition."
                    )

                parts = instruction.split()
                return_type = parts[1]
                function_name = parts[2]

                parameters = functions[function_name]["parameters"]
                parameter_text = ", ".join(parameters)

                output.append("")
                output.append(
                    f"{return_type} {function_name}"
                    f"({parameter_text}) {{"
                )

                indent = 1
                function_open = True
                declarations = set()

            elif instruction.startswith("PARAM "):
                continue

            elif instruction == "END FUNCTION":

                if not function_open:
                    raise CodeGeneratorError(
                        "Unexpected END FUNCTION."
                    )

                output.append("}")
                function_open = False

            elif instruction.startswith("DECLARE_ARRAY "):

                parts = instruction.split()

                if len(parts) != 4:
                    raise CodeGeneratorError(
                        f"Invalid array declaration: {instruction}"
                    )

                _, variable_type, variable_name, array_size = parts

                if variable_name not in declarations:
                    declarations.add(variable_name)

                    function_start = max(
                        i for i, line in enumerate(output)
                        if line.endswith(" {")
                    )

                    output.insert(
                        function_start + 1,
                        "    " * indent
                        + f"{variable_type} {variable_name}[{array_size}];"
                    )

            elif instruction.startswith("ARRAY_STORE "):

                array_instruction = instruction[len("ARRAY_STORE "):]

                if " = " not in array_instruction:
                    raise CodeGeneratorError(
                        f"Invalid array store: {instruction}"
                    )

                left, value = array_instruction.split(" = ", 1)

                value = self.format_expression(value)

                output.append(
                    "    " * indent
                    + f"{left.replace(' ', '')} = {value};"
                )

            elif instruction.startswith("DECLARE "):

                declaration = instruction[8:]
                parts = declaration.split(" = ", 1)

                left_parts = parts[0].split()

                if len(left_parts) != 2:
                    raise CodeGeneratorError(
                        f"Invalid declaration: {instruction}"
                    )

                variable_type, variable_name = left_parts

                if variable_name not in declarations:

                    declarations.add(variable_name)

                    function_start = max(
                        i for i, line in enumerate(output)
                        if line.endswith(" {")
                    )

                    output.insert(
                        function_start + 1,
                        "    " * indent
                        + f"{variable_type} {variable_name};"
                    )

                if len(parts) == 2:

                    initial_value = self.format_expression(
                        parts[1].strip()
                    )

                    output.append(
                        "    " * indent
                        + f"{variable_name} = {initial_value};"
                    )

            elif instruction.startswith("PRINT "):

                value = instruction[6:]

                if value == "NEWLINE":
                    output.append(
                        "    " * indent + "cout << endl;"
                    )
                else:
                    value = self.format_expression(value)

                    output.append(
                        "    " * indent
                        + f"cout << {value};"
                    )

            elif instruction.startswith("READ "):

                variable = instruction[5:]

                output.append(
                    "    " * indent
                    + f"cin >> {variable};"
                )

            elif instruction.startswith("RETURN "):

                value = instruction[7:]
                value = self.format_expression(value)

                output.append(
                    "    " * indent
                    + f"return {value};"
                )

            elif instruction.startswith("IF_FALSE "):

                condition, target = instruction[9:].rsplit(
                    " GOTO ", 1
                )

                condition = self.format_expression(condition)

                output.append(
                    "    " * indent
                    + f"if (!({condition})) goto {target};"
                )

            elif instruction.startswith("GOTO "):

                target = instruction[5:]

                output.append(
                    "    " * indent
                    + f"goto {target};"
                )

            elif instruction.startswith("LABEL "):

                label = instruction[6:]

                output.append(
                    "    " * indent + f"{label}: ;"
                )

            elif instruction.startswith("CALL "):

                call = self.format_expression(instruction[5:])

                output.append(
                    "    " * indent + call + ";"
                )

            elif (
                len(instruction.split()) >= 3
                and instruction.split()[1] == "="
            ):

                instruction = self.format_expression(instruction)

                output.append(
                    "    " * indent + instruction + ";"
                )

            else:
                raise CodeGeneratorError(
                    f"Unsupported instruction: {instruction}"
                )

        if function_open:
            raise CodeGeneratorError(
                "Unclosed function."
            )

        return "\n".join(output)
