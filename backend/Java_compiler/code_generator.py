
import re


class JavaCodeGenerator:

    IDENTIFIER = r"[A-Za-z_$][A-Za-z0-9_$]*|t\d+"

    ASSIGN_PATTERN = re.compile(
        rf"^({IDENTIFIER})\s*=\s*(.*?)$"
    )

    BINARY_PATTERN = re.compile(
        rf"^({IDENTIFIER}|-?\d+(?:\.\d+)?)\s*"
        r"([+\-*/%<>]=?|==|!=)\s*"
        rf"({IDENTIFIER}|-?\d+(?:\.\d+)?)$"
    )

    def __init__(self, intermediate_code):
        self.intermediate_code = intermediate_code[:]
        self.target_code = []

    # ======================================
    # HELPERS
    # ======================================

    def is_number(self, value):
        return bool(re.fullmatch(r"-?\d+(?:\.\d+)?", value.strip()))

    def is_identifier(self, value):
        return bool(re.fullmatch(self.IDENTIFIER, value.strip()))

    def emit(self, instruction):
        self.target_code.append(instruction)

    # ======================================
    # ASSIGNMENT GENERATION
    # ======================================

    def generate_assignment(self, target, expression):

        expression = expression.strip()

        # Binary expression
        match = self.BINARY_PATTERN.fullmatch(expression)

        if match:
            left, operator, right = match.groups()

            # Relational expression
            if operator in ("<", ">", "<=", ">=", "==", "!="):

                self.emit(f"LOAD R1, {left}")
                self.emit(f"LOAD R2, {right}")
                self.emit("CMP R1, R2")

                relation_map = {
                    "<": "SETLT",
                    ">": "SETGT",
                    "<=": "SETLE",
                    ">=": "SETGE",
                    "==": "SETEQ",
                    "!=": "SETNE"
                }

                self.emit(f"{relation_map[operator]} R1")
                self.emit(f"STORE {target}, R1")
                return

            # Arithmetic expression
            self.emit(f"LOAD R1, {left}")
            self.emit(f"LOAD R2, {right}")

            operation_map = {
                "+": "ADD",
                "-": "SUB",
                "*": "MUL",
                "/": "DIV",
                "%": "MOD"
            }

            self.emit(f"{operation_map[operator]} R1, R2")
            self.emit(f"STORE {target}, R1")
            return

        # Simple assignment / copy / constant
        self.emit(f"LOAD R1, {expression}")
        self.emit(f"STORE {target}, R1")

    # ======================================
    # CONDITIONAL JUMPS
    # ======================================

    def generate_conditional_jump(self, line):

        match = re.fullmatch(
            r"IF_FALSE\s+(\S+)\s+GOTO\s+(L\d+)",
            line
        )

        if match:
            condition, label = match.groups()
            self.emit(f"LOAD R1, {condition}")
            self.emit(f"JZ R1, {label}")
            return True

        match = re.fullmatch(
            r"IF_TRUE\s+(\S+)\s+GOTO\s+(L\d+)",
            line
        )

        if match:
            condition, label = match.groups()
            self.emit(f"LOAD R1, {condition}")
            self.emit(f"JNZ R1, {label}")
            return True

        return False

    # ======================================
    # SINGLE TAC INSTRUCTION
    # ======================================

    def generate_instruction(self, line):

        line = line.strip()

        if not line:
            return

        # Label
        if re.fullmatch(r"L\d+:", line):
            self.emit(line)
            return

        # Conditional jump
        if self.generate_conditional_jump(line):
            return

        # Unconditional jump
        match = re.fullmatch(r"GOTO\s+(L\d+)", line)

        if match:
            self.emit(f"JMP {match.group(1)}")
            return

        # Print
        match = re.fullmatch(r"PRINT\s+(.+)", line)

        if match:
            value = match.group(1).strip()
            self.emit(f"LOAD R1, {value}")
            self.emit("PRINT R1")
            return

        # Return
        match = re.fullmatch(r"RETURN(?:\s+(.+))?", line)

        if match:
            value = match.group(1)

            if value:
                self.emit(f"LOAD R1, {value.strip()}")

            self.emit("RET R1" if value else "RET")
            return

        # Assignment
        assignment = self.ASSIGN_PATTERN.fullmatch(line)

        if assignment:
            target, expression = assignment.groups()
            self.generate_assignment(target, expression)
            return

        # Unsupported instruction
        self.emit(f"; Unsupported TAC: {line}")

    # ======================================
    # COMPLETE CODE GENERATION
    # ======================================

    def generate(self):

        self.target_code = []

        self.emit("; ===== JAVA COMPILER PHASE 6 =====")
        self.emit("; Educational Target Pseudo-Assembly")
        self.emit("")

        for line in self.intermediate_code:
            self.generate_instruction(line)

        self.emit("")
        self.emit("; ===== END OF GENERATED CODE =====")

        return self.target_code


# ==========================================
# TEST CASES
# ==========================================

if __name__ == "__main__":

    test_cases = {

        "BASIC CONSTRUCTS": [
            "a = 10",
            "b = 20",
            "t1 = a + b",
            "c = t1",
            "t2 = c > 20",
            "IF_FALSE t2 GOTO L1",
            "t3 = c + 5",
            "c = t3",
            "GOTO L2",
            "L1:",
            "t4 = c - 5",
            "c = t4",
            "L2:",
            "PRINT c",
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
        ],

        "DO WHILE LOOP": [
            "k = 0",
            "L6:",
            "t7 = k + 1",
            "k = t7",
            "t8 = k < 5",
            "IF_TRUE t8 GOTO L6",
            "PRINT k",
            "RETURN 0"
        ]
    }

    print("\n========== JAVA CODE GENERATOR - PHASE 6 ==========")

    for test_name, tac in test_cases.items():

        generator = JavaCodeGenerator(tac)
        generated = generator.generate()

        print("\n" + "=" * 55)
        print("TEST:", test_name)
        print("=" * 55)

        print("\nIntermediate Code:")
        for line in tac:
            print(line)

        print("\nGenerated Target Code:")
        for line in generated:
            print(line)
