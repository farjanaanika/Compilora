from C_compiler.lexer import Lexer
from C_compiler.parser import Parser
from C_compiler.semantic_analyzer import SemanticAnalyzer
from C_compiler.intermediate_code import IntermediateCodeGenerator
from C_compiler.code_generator import CodeGenerator

source = """
int main() {
    int sum = 0;

    for (int i = 1; i <= 5; i++) {
        sum = sum + i;
    }

    if (sum > 10) {
        sum = sum + 5;
    }

    return sum;
}
"""

tokens = Lexer(source).tokenize()
print("LEXICAL ANALYSIS SUCCESSFUL")

ast = Parser(tokens).parse()
print("SYNTAX ANALYSIS SUCCESSFUL")

SemanticAnalyzer().analyze(ast)
print("SEMANTIC ANALYSIS SUCCESSFUL")

tac = IntermediateCodeGenerator().generate_from_ast(ast)
print("INTERMEDIATE CODE:")
print(tac)

print("TARGET CODE:")
print(CodeGenerator().generate(tac))
