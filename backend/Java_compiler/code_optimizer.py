
import re


class JavaCodeOptimizer:

    TEMP_PATTERN = re.compile(r"^t\d+$")

    ASSIGN_PATTERN = re.compile(
        r"^([A-Za-z_$][A-Za-z0-9_$]*|t\d+)\s*=\s*(.*?)$"
    )

    NUMBER_PATTERN = re.compile(r"^-?\d+(?:\.\d+)?$")

    CONTROL_PREFIXES = (
        "GOTO ",
        "IF_TRUE ",
        "IF_FALSE ",
        "RETURN",
        "PRINT"
    )

    def __init__(self, intermediate_code):
        self.original_code = intermediate_code[:]
        self.code = intermediate_code[:]

    # ======================================
    # HELPERS
    # ======================================

    def is_number(self, value):
        return bool(self.NUMBER_PATTERN.fullmatch(value.strip()))

    def number_value(self, value):
        value = value.strip()
        if "." in value:
            return float(value)
        return int(value)

    def format_number(self, value):
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        return str(value)

    def is_label(self, line):
        return bool(re.fullmatch(r"L\d+:", line.strip()))

    def is_control(self, line):
        line = line.strip()
        return (
            self.is_label(line)
            or line.startswith(self.CONTROL_PREFIXES)
        )

    def get_assignment(self, line):
        match = self.ASSIGN_PATTERN.fullmatch(line.strip())
        if not match:
            return None
        return match.group(1), match.group(2).strip()

    # ======================================
    # CONSTANT FOLDING
    # ======================================

    def constant_folding(self, line):

        assignment = self.get_assignment(line)
        if not assignment:
            return line

        target, expression = assignment

        pattern = (
            r"^(-?\d+(?:\.\d+)?)\s*"
            r"([+\-*/%])\s*"
            r"(-?\d+(?:\.\d+)?)$"
        )

        match = re.fullmatch(pattern, expression)
        if not match:
            return line

        left, operator, right = match.groups()

        a = self.number_value(left)
        b = self.number_value(right)

        try:
            if operator == "+":
                result = a + b
            elif operator == "-":
                result = a - b
            elif operator == "*":
                result = a * b
            elif operator == "/":
                if b == 0:
                    return line
                result = a / b
            elif operator == "%":
                if b == 0:
                    return line
                result = a % b
            else:
                return line

            return f"{target} = {self.format_number(result)}"

        except (ArithmeticError, ValueError, TypeError):
            return line

    # ======================================
    # ALGEBRAIC SIMPLIFICATION
    # ======================================

    def algebraic_simplification(self, line):

        assignment = self.get_assignment(line)
        if not assignment:
            return line

        target, expression = assignment

        match = re.fullmatch(
            r"([A-Za-z_$][\w$]*|t\d+)\s*([+\-])\s*0",
            expression
        )
        if match:
            return f"{target} = {match.group(1)}"

        match = re.fullmatch(
            r"0\s*\+\s*([A-Za-z_$][\w$]*|t\d+)",
            expression
        )
        if match:
            return f"{target} = {match.group(1)}"

        match = re.fullmatch(
            r"([A-Za-z_$][\w$]*|t\d+)\s*([*/])\s*1",
            expression
        )
        if match:
            return f"{target} = {match.group(1)}"

        match = re.fullmatch(
            r"1\s*\*\s*([A-Za-z_$][\w$]*|t\d+)",
            expression
        )
        if match:
            return f"{target} = {match.group(1)}"

        if (
            re.fullmatch(
                r"([A-Za-z_$][\w$]*|t\d+)\s*\*\s*0",
                expression
            )
            or re.fullmatch(
                r"0\s*\*\s*([A-Za-z_$][\w$]*|t\d+)",
                expression
            )
        ):
            return f"{target} = 0"

        return line

    # ======================================
    # CONSTANT PROPAGATION
    # ======================================

    def constant_propagation(self, code):

        result = []
        constants = {}

        for line in code:

            stripped = line.strip()

            if self.is_control(stripped):
                constants.clear()
                result.append(line)
                continue

            assignment = self.get_assignment(stripped)

            if not assignment:
                result.append(line)
                continue

            target, expression = assignment

            for variable, value in list(constants.items()):
                expression = re.sub(
                    rf"\b{re.escape(variable)}\b",
                    value,
                    expression
                )

            result.append(f"{target} = {expression}")

            if self.is_number(expression):
                constants[target] = expression
            else:
                constants.pop(target, None)

        return result

    # ======================================
    # COPY PROPAGATION
    # ======================================

    def copy_propagation(self, code):

        result = []
        copies = {}

        for line in code:

            stripped = line.strip()

            if self.is_control(stripped):
                copies.clear()
                result.append(line)
                continue

            assignment = self.get_assignment(stripped)

            if not assignment:
                result.append(line)
                continue

            target, expression = assignment

            for variable, source in list(copies.items()):
                expression = re.sub(
                    rf"\b{re.escape(variable)}\b",
                    source,
                    expression
                )

            result.append(f"{target} = {expression}")

            if re.fullmatch(
                r"[A-Za-z_$][\w$]*|t\d+",
                expression
            ):
                if target != expression:
                    copies[target] = expression
                else:
                    copies.pop(target, None)
            else:
                copies.pop(target, None)

            # Invalidate copies depending on a reassigned variable
            for variable, source in list(copies.items()):
                if source == target and variable != target:
                    copies.pop(variable, None)

        return result

    # ======================================
    # DEAD TEMPORARY ELIMINATION
    # ======================================

    def dead_code_elimination(self, code):

        result = code[:]
        changed = True

        while changed:

            changed = False
            new_result = []

            for index, line in enumerate(result):

                assignment = self.get_assignment(line)

                if not assignment:
                    new_result.append(line)
                    continue

                target, expression = assignment

                if not self.TEMP_PATTERN.fullmatch(target):
                    new_result.append(line)
                    continue

                used = False

                for other_index in range(index + 1, len(result)):

                    other = result[other_index].strip()

                    # Check usage BEFORE checking control flow.
                    # A temporary may be used in IF_TRUE, IF_FALSE or PRINT.
                    if re.search(
                        rf"\b{re.escape(target)}\b",
                        other
                    ):
                        used = True
                        break

                    if self.is_control(other):
                        break

                if not used:
                    changed = True
                    continue

                new_result.append(line)

            result = new_result

        return result

    # ======================================
    # OPTIMIZATION PIPELINE
    # ======================================

    def optimize(self):

        code = self.original_code[:]

        code = [
            self.constant_folding(line)
            for line in code
        ]

        code = [
            self.algebraic_simplification(line)
            for line in code
        ]

        code = self.constant_propagation(code)

        code = self.copy_propagation(code)

        code = [
            self.constant_folding(line)
            for line in code
        ]

        code = [
            self.algebraic_simplification(line)
            for line in code
        ]

        code = self.dead_code_elimination(code)

        self.code = code
        return code


# ==========================================
# TEST CASES
# ==========================================

if __name__ == "__main__":

    test_cases = {

        "BASIC OPTIMIZATION": [
            "a = 10",
            "b = 20",
            "t1 = 10 + 20",
            "c = t1",
            "t2 = c + 0",
            "d = t2",
            "t3 = d * 1",
            "e = t3",
            "t4 = 5 * 2",
            "x = t4",
            "RETURN 0"
        ],

        "WHILE LOOP": [
            "i = 0",
            "sum = 0",
            "L1:",
            "t1 = i < 5",
            "IF_FALSE t1 GOTO L2",
            "t2 = sum + i",
            "sum = t2",
            "t3 = i + 1",
            "i = t3",
            "GOTO L1",
            "L2:",
            "PRINT sum",
            "RETURN 0"
        ],

        "FOR LOOP": [
            "j = 0",
            "sum = 0",
            "L3:",
            "t4 = j < 5",
            "IF_FALSE t4 GOTO L5",
            "t5 = sum + j",
            "sum = t5",
            "L4:",
            "t6 = j + 1",
            "j = t6",
            "GOTO L3",
            "L5:",
            "PRINT sum",
            "RETURN 0"
        ]
    }

    print("\n========== JAVA CODE OPTIMIZER - PHASE 5 ==========")

    for test_name, sample_code in test_cases.items():

        optimizer = JavaCodeOptimizer(sample_code)
        optimized = optimizer.optimize()

        print("\n" + "=" * 55)
        print("TEST:", test_name)
        print("=" * 55)

        print("\nOriginal Intermediate Code:")
        for line in sample_code:
            print(line)

        print("\nOptimized Intermediate Code:")
        for line in optimized:
            print(line)
