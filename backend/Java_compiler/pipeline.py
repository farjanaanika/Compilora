
import re
import subprocess
import tempfile
from pathlib import Path

from Java_compiler.lexer import Lexer, LexerError
from Java_compiler.parser import Parser, ParserError
from Java_compiler.semantic_analyzer import SemanticAnalyzer, SemanticError
from Java_compiler.intermediate_code import IntermediateCodeGenerator
from Java_compiler.code_optimizer import CodeOptimizer
from Java_compiler.code_generator import CodeGenerator


class JavaCompiler:

    def show_error(self, phase, error):
        print(f"\n{phase} ERROR")
        print(f"Reason: {error}")
        return None

    def javac_check(self, source):
        # Find the class name so the temporary filename matches Java rules.
        match = re.search(
            r"\b(?:public\s+)?class\s+([A-Za-z_$][A-Za-z0-9_$]*)",
            source
        )

        class_name = match.group(1) if match else "Test"

        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                java_file = Path(temp_dir) / f"{class_name}.java"
                java_file.write_text(source, encoding="utf-8")

                result = subprocess.run(
                    ["javac", str(java_file)],
                    capture_output=True,
                    text=True
                )

                if result.returncode != 0:
                    print("\nJAVAC COMPILER ERROR")
                    print(result.stderr.strip())
                    return False

            return True

        except FileNotFoundError:
            print("\nERROR: javac was not found.")
            print("Please install the JDK or add javac to PATH.")
            return False

    def compile(self, source):

        print("\n1. LEXICAL ANALYSIS")

        try:
            tokens = Lexer(source).tokenize()
            print("Lexical Analysis Successful")

        except LexerError as error:
            return self.show_error("LEXICAL ANALYSIS", error)

        print("\n2. SYNTAX ANALYSIS")

        try:
            ast = Parser(tokens).parse()
            print("Syntax Analysis Successful")

        except ParserError:
            # Use javac to display native Java compiler diagnostics.
            self.javac_check(source)
            return None

        print("\n3. SEMANTIC ANALYSIS")

        try:
            SemanticAnalyzer().analyze(ast)
            print("Semantic Analysis Successful")

        except SemanticError as error:
            return self.show_error("SEMANTIC ANALYSIS", error)

        print("\n4. INTERMEDIATE CODE GENERATION")

        try:
            intermediate_code = IntermediateCodeGenerator().generate(ast)
            print("\n".join(intermediate_code))

        except Exception as error:
            return self.show_error(
                "INTERMEDIATE CODE GENERATION", error
            )

        print("\n5. CODE OPTIMIZATION")

        try:
            optimized_code = CodeOptimizer().optimize(intermediate_code)
            print("\n".join(optimized_code))

        except Exception as error:
            return self.show_error("CODE OPTIMIZATION", error)

        print("\n6. TARGET CODE GENERATION")

        try:
            target_code = CodeGenerator().generate(ast)
            print(target_code)

        except Exception as error:
            return self.show_error("TARGET CODE GENERATION", error)

        return target_code
