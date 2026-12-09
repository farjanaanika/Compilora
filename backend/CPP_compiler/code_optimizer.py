
class CodeOptimizer:

    def optimize(self, instructions):
        optimized = []
        constants = {}

        for instruction in instructions:
            parts = instruction.split()

            # Handle array instructions safely
            if (
                instruction.startswith("DECLARE_ARRAY ")
                or instruction.startswith("ARRAY_STORE ")
                or instruction.startswith("ARRAY_LOAD ")
                or "[" in instruction
            ):
                optimized.append(instruction)
                continue

            # Constant propagation
            if len(parts) == 3 and parts[1] == "=":
                variable = parts[0]
                value = parts[2]

                if value.isdigit():
                    constants[variable] = value

                elif value in constants:
                    constants[variable] = constants[value]
                    instruction = f"{variable} = {constants[value]}"

                else:
                    constants.pop(variable, None)

            # Replace constants in PRINT
            if instruction.startswith("PRINT "):
                variable = instruction[6:]

                if variable in constants:
                    instruction = f"PRINT {constants[variable]}"

            optimized.append(instruction)

        return optimized
