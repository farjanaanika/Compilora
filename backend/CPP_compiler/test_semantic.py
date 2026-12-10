
from CPP_compiler.lexer import Lexer
from CPP_compiler.parser import Parser
from CPP_compiler.semantic_analyzer import SemanticAnalyzer, SemanticError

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

try:
    tokens = Lexer(sample_code).tokenize()
    ast = Parser(tokens).parse()

    analyzer = SemanticAnalyzer()
    analyzer.analyze(ast)

    print("C++ SEMANTIC ANALYSIS SUCCESSFUL")

except SemanticError as error:
    print("SEMANTIC ERROR:", error)

except Exception as error:
    print("ERROR:", error)
