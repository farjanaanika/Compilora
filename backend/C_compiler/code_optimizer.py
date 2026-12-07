
import re


class CodeOptimizer:

    BINARY_PATTERN = re.compile(
        r"^(-?\d+(?:\.\d+)?)\s*([+\-*/%])\s*(-?\d+(?:\.\d+)?)$"
    )

    NUMBER_PATTERN = re.compile(r"^-?\d+(?:\.\d+)?$")

    ASSIGNMENT_PATTERN = re.compile(
        r"^([A-Za-z_]\w*)\s*=\s*(.+)$"
    )

    def __init__(self):
        self.constants = {}

    def is_number(self, value):
        return bool(self.NUMBER_PATTERN.fullmatch(value.strip()))

    def format_number(self, value):
        if isinstance(value, float) and value.is_integer():
            return str(int(value))

        return str(value)

    def calculate(self, left, operator, right):
        a = float(left)
        b = float(right)

        try:
            if operator == "+":
                result = a + b
            elif operator == "-":
                result = a - b
            elif operator == "*":
                result = a * b
            elif operator == "/":
                if b == 0:
                    return None
                result = a / b
            elif operator == "%":
                if b == 0:
                    return None
                result = a % b
            else:
                return None

            if "." not in left and "." not in right:
                if result.is_integer():
                    return self.format_number(result)

            return self.format_number(result)

        except (ValueError, ZeroDivisionError):
            return None

    def propagate(self, expression):
        expression = expression.strip()

        # Replace known numeric constants.
        for variable, value in sorted(
            self.constants.items(),
            key=lambda item: len(item[0]),
            reverse=True
        ):
            expression = re.sub(
                rf"\b{re.escape(variable)}\b",
                value,
                expression
            )

        return expression

    def fold_expression(self, expression):
        expression = expression.strip()

        match = self.BINARY_PATTERN.fullmatch(expression)

        if match:
            left, operator, right = match.groups()

            result = self.calculate(left, operator, right)

            if result is not None:
                return result

        return expression

    def simplify_expression(self, expression):
        expression = expression.strip()

        # Constant folding.
        expression = self.fold_expression(expression)

        # Algebraic simplification.
        match = re.fullmatch(
            r"([A-Za-z_]\w*)\s*([+\-*/])\s*(-?\d+(?:\.\d+)?)",
            expression
        )

        if match:
            variable, operator, number = match.groups()
            value = float(number)

            if operator == "+" and value == 0:
                return variable

            if operator == "-" and value == 0:
                return variable

            if operator == "*" and value == 1:
                return variable

            if operator == "*" and value == 0:
                return "0"

            if operator == "/" and value == 1:
                return variable

        return expression

    def is_control_flow(self, line):
        stripped = line.strip()

        return (
            stripped.endswith(":")
            or stripped.startswith("goto ")
            or stripped.startswith("if ")
            or stripped.startswith("ifFalse ")
            or stripped.startswith("return")
            or stripped.startswith("func ")
            or stripped.startswith("FUNCTION ")
            or stripped.startswith("endfunc ")
            or stripped.startswith("END FUNCTION ")
        )

    def optimize_line(self, line):
        stripped = line.strip()

        if not stripped:
            return line

        # Preserve labels and control-flow instructions.
        if self.is_control_flow(stripped):
            updated = self.propagate(stripped)
            self.constants.clear()
            return updated

        # Preserve function parameters and function calls.
        if stripped.startswith("param "):
            return "param " + self.propagate(
                stripped[len("param "):]
            )

        assignment = self.ASSIGNMENT_PATTERN.fullmatch(stripped)

        if not assignment:
            return line

        variable, expression = assignment.groups()

        # Apply constant propagation.
        expression = self.propagate(expression)

        # Apply constant folding and algebraic simplification.
        expression = self.simplify_expression(expression)

        # Remove old value before updating the variable.
        self.constants.pop(variable, None)

        # Store only numeric constants.
        if self.is_number(expression):
            self.constants[variable] = expression

        return f"{variable} = {expression}"

    def optimize(self, intermediate_code):
        self.constants = {}

        lines = intermediate_code.splitlines()
        optimized_lines = []

        for line in lines:
            optimized = self.optimize_line(line)
            optimized_lines.append(optimized)

        return "\n".join(optimized_lines)


if __name__ == "__main__":

    print("========== C CODE OPTIMIZER - PHASE 5 ==========")

    sample_code = """
FUNCTION main:
a = 10
b = 20
t1 = 10 + 20
c = t1
t2 = c + 0
d = t2
t3 = d * 1
e = t3
i = 0
L1:
ifFalse i < 5 goto L2
t4 = i + 1
i = t4
goto L1
L2:
return 0
END FUNCTION main
"""

    optimizer = CodeOptimizer()
    optimized_code = optimizer.optimize(sample_code)

    print("\nOriginal Intermediate Code:")
    print(sample_code)

    print("\nOptimized Intermediate Code:")
    print(optimized_code)

    print("\nOptimization Completed Successfully!")
