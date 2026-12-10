
from CPP_compiler.lexer import Lexer
from CPP_compiler.parser import Parser
from CPP_compiler.semantic_analyzer import SemanticAnalyzer
from CPP_compiler.intermediate_code import IntermediateCodeGenerator
from CPP_compiler.code_optimizer import CodeOptimizer

sample_code = """
#include <iostream>
using namespace std;

int main() {
    int age = 20;
    int marks = 90;

    cout << age << endl;
    marks = 95;

    while (age < 23) {
        cout << age << endl;
        age = age + 1;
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

print("C++ CODE OPTIMIZATION SUCCESSFUL")
print("-" * 55)

for instruction in optimized_code:
    print(instruction)
