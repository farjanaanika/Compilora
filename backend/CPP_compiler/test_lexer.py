
from CPP_compiler.lexer import Lexer, LexerError

sample_code = """
#include <iostream>
using namespace std;

int main() {
    int age = 20;
    cout << "Hello C++!" << endl;
    return 0;
}
"""

try:
    tokens = Lexer(sample_code).tokenize()

    print("C++ LEXICAL ANALYSIS SUCCESSFUL")
    print("-" * 55)

    for token in tokens:
        print(token)

except LexerError as error:
    print("LEXICAL ERROR:", error)
