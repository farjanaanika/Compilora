from intermediate_code import IntermediateCodeGenerator
from code_optimizer import CodeOptimizer
from code_generator import CodeGenerator

source = """
int main() {
    int a = 10;
    int b = 20;
    int c = a + b;
    return c;
}
"""

icg = IntermediateCodeGenerator()
optimizer = CodeOptimizer()
generator = CodeGenerator()

tac = icg.generate_from_source(source)

print("\n========== ORIGINAL TAC ==========")
print(tac)

optimized_tac = optimizer.optimize(tac)

print("\n========== TARGET CODE ==========")
print(generator.generate(optimized_tac))
