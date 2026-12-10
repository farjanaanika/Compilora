
from CPP_compiler.lexer import Lexer
from CPP_compiler.parser import Parser
from CPP_compiler.semantic_analyzer import SemanticAnalyzer
from CPP_compiler.intermediate_code import IntermediateCodeGenerator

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

print("C++ INTERMEDIATE CODE GENERATION SUCCESSFUL")
print("-" * 55)

for instruction in intermediate_code:
    print(instruction)
