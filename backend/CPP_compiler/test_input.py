from CPP_compiler.lexer import Lexer
from CPP_compiler.parser import Parser
from CPP_compiler.semantic_analyzer import SemanticAnalyzer
from CPP_compiler.intermediate_code import IntermediateCodeGenerator
from CPP_compiler.code_optimizer import CodeOptimizer
from CPP_compiler.code_generator import CodeGenerator
import subprocess


sample_code = """
#include <iostream>
using namespace std;

int main() {
    int number = 0;

    cout << "Enter a number:" << endl;
    cin >> number;

    if (number > 0) {
        cout << "Positive" << endl;
    } else {
        cout << "Not positive" << endl;
    }

    return 0;
}
"""


tokens = Lexer(sample_code).tokenize()
ast = Parser(tokens).parse()

SemanticAnalyzer().analyze(ast)

generator = IntermediateCodeGenerator()
intermediate_code = generator.generate_from_ast(ast)

optimizer = CodeOptimizer()
optimized_code = optimizer.optimize(intermediate_code)

code_generator = CodeGenerator()

print("OPTIMIZED INTERMEDIATE CODE:")
print("\n".join(optimized_code))

target_code = code_generator.generate(optimized_code)

print("\nGENERATED C++ CODE:")
print(target_code)

result = subprocess.run(
    ["g++", "-x", "c++", "-o", "test_input.exe", "-"],
    input=target_code,
    capture_output=True,
    text=True
)

if result.returncode == 0:
    print("\nC++ COMPILATION SUCCESSFUL")

    execution = subprocess.run(
        ["test_input.exe"],
        input="5\n",
        capture_output=True,
        text=True
    )

    print("\nPROGRAM OUTPUT:")
    print(execution.stdout)

else:
    print("\nC++ COMPILATION FAILED:")
    print(result.stderr)