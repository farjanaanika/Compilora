
import subprocess
import tempfile
from pathlib import Path

from CPP_compiler.lexer import Lexer, LexerError
from CPP_compiler.parser import Parser, ParserError
from CPP_compiler.semantic_analyzer import SemanticAnalyzer, SemanticError
from CPP_compiler.intermediate_code import IntermediateCodeGenerator
from CPP_compiler.code_optimizer import CodeOptimizer
from CPP_compiler.code_generator import CodeGenerator


class CPPCompiler:

    def gpp_check(self, source):
        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                cpp_file = Path(temp_dir) / "GeneratedProgram.cpp"
                cpp_file.write_text(source, encoding="utf-8")

                result = subprocess.run(
                    [
                        "g++",
                        "-std=c++11",
                        "-Wall",
                        "-Wextra",
                        "-Werror=int-conversion",
                        "-fsyntax-only",
                        "-fno-diagnostics-color",
                        str(cpp_file)
                    ],
                    capture_output=True,
                    text=True
                )

                if result.stderr.strip():
                    print(result.stderr.strip())

                if result.returncode != 0:
                    print("\nG++ COMPILER ERROR")
                    return False

            return True

        except FileNotFoundError:
            print("\nERROR: G++ was not found.")
            return False

    def compile(self, source):

        print("\n1. LEXICAL ANALYSIS")

        try:
            tokens = Lexer(source).tokenize()
            print("Lexical Analysis Successful")
        except LexerError as error:
            print("\nLEXICAL ANALYSIS ERROR")
            print(error)
            return None


        print("\n3. SYNTAX ANALYSIS")

        try:
            ast = Parser(tokens).parse()
            print("Syntax Analysis Successful")
        except ParserError as error:
            print("\nSYNTAX ANALYSIS ERROR")
            print(error)
            return None

        print("\n4. SEMANTIC ANALYSIS")

        try:
            SemanticAnalyzer().analyze(ast)
            print("Semantic Analysis Successful")
            print("\nG++ SYNTAX AND SEMANTIC VALIDATION")
            if not self.gpp_check(source):
                return None
            print("G++ Validation Successful")
        except SemanticError as error:
            print("\nSEMANTIC ANALYSIS ERROR")
            print(error)
            return None

        print("\n5. INTERMEDIATE CODE GENERATION")

        try:
            intermediate_code = (
                IntermediateCodeGenerator().generate_from_ast(ast)
            )
            print("Intermediate Code Generation Successful")
            print("\n".join(intermediate_code))
        except Exception as error:
            print("\nINTERMEDIATE CODE GENERATION ERROR")
            print(error)
            return None

        print("\n6. CODE OPTIMIZATION")

        try:
            optimized_code = CodeOptimizer().optimize(intermediate_code)
            print("Code Optimization Successful")
            print("\n".join(optimized_code))
        except Exception as error:
            print("\nCODE OPTIMIZATION ERROR")
            print(error)
            return None

        print("\n7. TARGET CODE GENERATION")

        try:
            target_code = CodeGenerator().generate(optimized_code)
            print("Code Generation Successful")
            print(target_code)
            return target_code
        except Exception as error:
            print("\nCODE GENERATION ERROR")
            print(error)
            return None


if __name__ == "__main__":

    source = """
#include <iostream>
using namespace std;

int main() {
    int a = 10, b = 20, c = 30;
    cout << a << " " << b << " " << c << endl;
    return 0;
}
"""

    compiler = CPPCompiler()
    target_code = compiler.compile(source)

    if target_code:
        print("\n8. G++ TARGET CODE VALIDATION")

        with tempfile.TemporaryDirectory() as temp_dir:
            cpp_file = Path(temp_dir) / "GeneratedProgram.cpp"
            exe_file = Path(temp_dir) / "GeneratedProgram.exe"

            cpp_file.write_text(target_code, encoding="utf-8")

            result = subprocess.run(
                [
                    "g++",
                    "-std=c++11",
                    str(cpp_file),
                    "-o",
                    str(exe_file)
                ],
                capture_output=True,
                text=True
            )

            if result.returncode == 0:
                print("Target Code Compilation Successful")

                execution = subprocess.run(
                    [str(exe_file)],
                    input="10 20\n",
                    capture_output=True,
                    text=True
                )

                if execution.returncode == 0:
                    print("\nPROGRAM OUTPUT:")
                    print(execution.stdout)
                else:
                    print("\nPROGRAM EXECUTION ERROR")
                    print(execution.stderr)
            else:
                print("\nTARGET CODE COMPILATION ERROR")
                print(result.stderr)
