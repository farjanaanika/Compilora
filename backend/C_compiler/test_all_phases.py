
import subprocess
import tempfile
from pathlib import Path

from C_compiler.lexer import Lexer, LexerError
from C_compiler.parser import Parser, ParserError
from C_compiler.semantic_analyzer import SemanticAnalyzer, SemanticError
from C_compiler.intermediate_code import IntermediateCodeGenerator
from C_compiler.code_generator import CodeGenerator


class CCompiler:

    def gcc_check(self, source):
        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                c_file = Path(temp_dir) / "GeneratedProgram.c"

                c_file.write_text(source, encoding="utf-8")

                result = subprocess.run(
                    [
                        "gcc",
                        "-std=c11",
                        "-Wall",
                        "-Werror=int-conversion",
                        "-Werror=incompatible-pointer-types",
                        "-fsyntax-only",
                        "-fno-diagnostics-color",
                        str(c_file)
                    ],
                    capture_output=True,
                    text=True
                )
                if result.stderr.strip():
                    print(result.stderr.strip())

                if result.returncode != 0:
                    print("\nGCC COMPILER ERROR")
                    return False

            return True

        except FileNotFoundError:
            print("\nERROR: GCC was not found.")
            print("Please install GCC or add it to PATH.")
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

        print("\n2. GCC SYNTAX AND SEMANTIC VALIDATION")

        if not self.gcc_check(source):
            return None

        print("GCC Validation Successful")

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

        except SemanticError as error:
            print("\nSEMANTIC ANALYSIS ERROR")
            print(error)
            return None

        print("\n5. INTERMEDIATE CODE GENERATION")

        try:
            tac = IntermediateCodeGenerator().generate_from_ast(ast)
            print("Intermediate Code Generation Successful")
            print(tac)

        except Exception as error:
            print("\nINTERMEDIATE CODE GENERATION ERROR")
            print(error)
            return None

        print("\n6. CODE GENERATION")

        try:
            target = CodeGenerator().generate(tac)
            print("Code Generation Successful")
            print(target)
            return target

        except Exception as error:
            print("\nCODE GENERATION ERROR")
            print(error)
            return None


if __name__ == "__main__":

    source = """
    int main() {
    int a = 10;
    int b = 20;
    int c = a + b;
    return c;
    }
"""

    compiler = CCompiler()
    compiler.compile(source)
