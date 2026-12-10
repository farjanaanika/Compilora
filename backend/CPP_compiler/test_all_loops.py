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
    int age = 20;

    if (age < 25) {
        cout << "Young" << endl;
    } else {
        cout << "Adult" << endl;
    }

    int count = 0;

    while (count < 2) {
        cout << count << endl;
        count = count + 1;
    }

    int i = 0;

    do {
        cout << i << endl;
        i = i + 1;
    } while (i < 2);

    for (int j = 0; j < 3; j = j + 1) {
        cout << j << endl;
    }

    for (int a = 0; a < 2; a = a + 1) {
        for (int b = 0; b < 2; b = b + 1) {
            cout << a << endl;
            cout << b << endl;
        }
    }

    int marks = 85;

    if (marks >= 80) {
        if (marks >= 90) {
            cout << "Excellent" << endl;
        } else {
            cout << "Very Good" << endl;
        }
    } else {
        cout << "Keep Practicing" << endl;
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

print("\nC++ CODE GENERATION SUCCESSFUL")
print("-" * 55)
print(target_code)

result = subprocess.run(
    ["g++", "-x", "c++", "-o", "test.exe", "-"],
    input=target_code,
    capture_output=True,
    text=True
)

if result.returncode == 0:
    print("\nC++ COMPILATION SUCCESSFUL")

    execution = subprocess.run(
        ["test.exe"],
        capture_output=True,
        text=True
    )

    print("\nPROGRAM OUTPUT:")
    print(execution.stdout)

else:
    print("\nC++ COMPILATION FAILED:")
    print(result.stderr)