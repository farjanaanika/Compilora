
from CPP_compiler.lexer import Lexer
from CPP_compiler.parser import Parser, ParserError

sample_code = """
#include <iostream>
using namespace std;

int main() {
    int age = 20;

    if (age < 25) {
        cout << "Young" << endl;
    }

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

    print("C++ SYNTAX ANALYSIS SUCCESSFUL")
    print("-" * 55)
    print(ast)

except Exception as error:
    print("PARSER ERROR:", error)
