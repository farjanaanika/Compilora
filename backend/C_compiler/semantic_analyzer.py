
from lexer import Lexer, LexerError


class SemanticError(Exception):
    pass


class SemanticAnalyzer:
    TYPE_KEYWORDS = {"int", "float", "double", "char", "void"}

    BUILT_IN_FUNCTIONS = {
        "printf", "scanf", "getchar", "putchar",
        "puts", "gets", "strlen", "sizeof"
    }

    ASSIGNMENT_OPERATORS = {
        "=", "+=", "-=", "*=", "/=", "%="
    }

    PRECEDENCE = {
        "=": 1, "+=": 1, "-=": 1, "*=": 1, "/=": 1, "%=": 1,
        "||": 2, "&&": 3,
        "==": 4, "!=": 4,
        "<": 5, ">": 5, "<=": 5, ">=": 5,
        "+": 6, "-": 6,
        "*": 7, "/": 7, "%": 7
    }

    def __init__(self, tokens):
        self.tokens = tokens
        self.position = 0
        self.scopes = [{}]
        self.loop_depth = 0
        self.functions = set(self.BUILT_IN_FUNCTIONS)

        self._collect_function_names()

    def _collect_function_names(self):
        for i in range(len(self.tokens) - 2):
            if (
                self.tokens[i].value in self.TYPE_KEYWORDS
                and self.tokens[i + 1].type == "IDENTIFIER"
                and self.tokens[i + 2].value == "("
            ):
                self.functions.add(self.tokens[i + 1].value)

    def current(self):
        if self.position < len(self.tokens):
            return self.tokens[self.position]
        return None

    def check(self, value):
        token = self.current()
        return token is not None and token.value == value

    def advance(self):
        token = self.current()
        if token is not None:
            self.position += 1
        return token

    def error(self, message, token=None):
        token = token or self.current()

        if token is None:
            raise SemanticError(message + " at end of input.")

        raise SemanticError(
            f"Line {token.line}, Column {token.column}: {message}"
        )

    def expect(self, value):
        if not self.check(value):
            self.error(f"Expected {value!r}, found {self.current().value!r}")
        return self.advance()

    def expect_identifier(self):
        token = self.current()

        if token is None or token.type != "IDENTIFIER":
            self.error("Expected an identifier")

        return self.advance()

    def push_scope(self):
        self.scopes.append({})

    def pop_scope(self):
        if len(self.scopes) > 1:
            self.scopes.pop()

    def declare_variable(self, name, data_type, token):
        current_scope = self.scopes[-1]

        if name in current_scope:
            self.error(f"Duplicate declaration of variable '{name}'", token)

        current_scope[name] = data_type

    def lookup_variable(self, name, token):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]

        self.error(f"Undeclared variable '{name}'", token)

    def analyze(self):
        while self.current() is not None:
            self.parse_statement()

        return True

    def parse_statement(self):
        token = self.current()

        if token is None:
            return

        if self.check("{"):
            self.parse_block()

        elif self.check("if"):
            self.parse_if()

        elif self.check("while"):
            self.parse_while()

        elif self.check("for"):
            self.parse_for()

        elif self.check("do"):
            self.parse_do_while()

        elif self.check("return"):
            self.parse_return()

        elif self.check("break"):
            self.parse_break()

        elif self.check("continue"):
            self.parse_continue()

        elif self.check(";"):
            self.advance()

        elif token.type == "KEYWORD" and token.value in self.TYPE_KEYWORDS:
            self.parse_declaration()

        else:
            self.parse_expression()
            self.expect(";")

    def parse_block(self):
        self.expect("{")
        self.push_scope()

        try:
            while self.current() is not None and not self.check("}"):
                self.parse_statement()

            self.expect("}")

        finally:
            self.pop_scope()

    def parse_declaration(self, expect_semicolon=True):
        type_token = self.advance()
        data_type = type_token.value

        name_token = self.expect_identifier()
        name = name_token.value

        # Function declaration or definition
        if self.check("("):
            self.functions.add(name)

            self.advance()
            self.push_scope()

            try:
                if not self.check(")"):
                    if self.check("void") and self.position + 1 < len(self.tokens) and self.tokens[self.position + 1].value == ")":
                        self.advance()
                    else:
                        while True:
                            parameter_type_token = self.current()

                            if (
                                parameter_type_token is None
                                or parameter_type_token.value not in self.TYPE_KEYWORDS
                            ):
                                self.error("Expected parameter data type")

                            parameter_type = self.advance().value

                            if parameter_type == "void" and self.check(")"):
                                break

                            parameter_token = self.expect_identifier()

                            self.declare_variable(
                                parameter_token.value,
                                parameter_type,
                                parameter_token
                            )

                            if not self.check(","):
                                break

                            self.advance()

                self.expect(")")

                if self.check("{"):
                    self.parse_block()
                else:
                    self.expect(";")

            finally:
                self.pop_scope()

            return

        # Variable declaration
        while True:
            self.declare_variable(name, data_type, name_token)

            if self.check("="):
                self.advance()
                self.parse_expression()

            if not self.check(","):
                break

            self.advance()
            name_token = self.expect_identifier()
            name = name_token.value

        if expect_semicolon:
            self.expect(";")

    def parse_if(self):
        self.expect("if")
        self.expect("(")
        self.parse_expression()
        self.expect(")")

        self.parse_statement()

        if self.check("else"):
            self.advance()
            self.parse_statement()

    def parse_while(self):
        self.expect("while")
        self.expect("(")
        self.parse_expression()
        self.expect(")")

        self.loop_depth += 1

        try:
            self.parse_statement()
        finally:
            self.loop_depth -= 1

    def parse_for(self):
        self.expect("for")
        self.expect("(")
        self.push_scope()

        try:
            if not self.check(";"):
                token = self.current()

                if token.type == "KEYWORD" and token.value in self.TYPE_KEYWORDS:
                    self.parse_declaration(False)
                else:
                    self.parse_expression()

            self.expect(";")

            if not self.check(";"):
                self.parse_expression()

            self.expect(";")

            if not self.check(")"):
                self.parse_expression()

            self.expect(")")

            self.loop_depth += 1

            try:
                self.parse_statement()
            finally:
                self.loop_depth -= 1

        finally:
            self.pop_scope()

    def parse_do_while(self):
        self.expect("do")

        self.loop_depth += 1

        try:
            self.parse_statement()
        finally:
            self.loop_depth -= 1

        self.expect("while")
        self.expect("(")
        self.parse_expression()
        self.expect(")")
        self.expect(";")

    def parse_return(self):
        self.expect("return")

        if not self.check(";"):
            self.parse_expression()

        self.expect(";")

    def parse_break(self):
        token = self.advance()

        if self.loop_depth == 0:
            self.error("'break' statement must be inside a loop", token)

        self.expect(";")

    def parse_continue(self):
        token = self.advance()

        if self.loop_depth == 0:
            self.error("'continue' statement must be inside a loop", token)

        self.expect(";")

    def parse_expression(self, minimum_precedence=1):
        left = self.parse_unary()

        while self.current() is not None:
            operator_token = self.current()
            operator = operator_token.value

            if operator not in self.PRECEDENCE:
                break

            precedence = self.PRECEDENCE[operator]

            if precedence < minimum_precedence:
                break

            self.advance()

            next_precedence = (
                precedence if precedence == 1 else precedence + 1
            )

            right = self.parse_expression(next_precedence)

            if operator in self.ASSIGNMENT_OPERATORS:
                if left[0] != "identifier":
                    self.error("Invalid assignment target", operator_token)

                self.lookup_variable(left[1], left[2])

        return ("expression",)

    def parse_unary(self):
        if self.check("+") or self.check("-") or self.check("!"):
            self.advance()
            return self.parse_unary()

        if self.check("++") or self.check("--"):
            operator_token = self.advance()
            operand = self.parse_unary()

            if operand[0] != "identifier":
                self.error("Increment/decrement requires a variable", operator_token)

            self.lookup_variable(operand[1], operand[2])
            return ("expression",)

        if self.check("&") or self.check("*"):
            self.advance()
            return self.parse_unary()

        result = self.parse_primary()

        while self.check("++") or self.check("--"):
            operator_token = self.advance()

            if result[0] != "identifier":
                self.error("Increment/decrement requires a variable", operator_token)

            self.lookup_variable(result[1], result[2])
            result = ("expression",)

        return result

    def parse_primary(self):
        token = self.current()

        if token is None:
            self.error("Unexpected end of expression")

        if self.check("("):
            self.advance()
            self.parse_expression()
            self.expect(")")
            return ("expression",)

        if token.type in {"NUMBER", "STRING", "CHAR"}:
            self.advance()
            return ("literal",)

        if token.type == "IDENTIFIER":
            self.advance()
            name = token.value

            if self.check("("):
                if name not in self.functions:
                    self.error(f"Call to undeclared function '{name}'", token)

                self.advance()

                if not self.check(")"):
                    self.parse_expression()

                    while self.check(","):
                        self.advance()
                        self.parse_expression()

                self.expect(")")
                return ("expression",)

            self.lookup_variable(name, token)
            return ("identifier", name, token)

        self.error(f"Unexpected token {token.value!r}", token)


if __name__ == "__main__":
    sample_code = """
    int main() {
        int age = 20;
        int sum = 0;

        if (age > 18) {
            sum = sum + age;
        }

        for (int i = 0; i < 5; i++) {
            sum += i;
        }

        while (sum < 100) {
            sum++;
            if (sum == 50) {
                continue;
            }
            if (sum == 80) {
                break;
            }
        }

        do {
            sum--;
        } while (sum > 90);

        printf("%d", sum);
        return 0;
    }
    """

    print("========== C SEMANTIC ANALYZER - PHASE 3 ==========")

    try:
        tokens = Lexer(sample_code).tokenize()
        analyzer = SemanticAnalyzer(tokens)
        analyzer.analyze()

        print("SEMANTIC ANALYSIS SUCCESSFUL")
        print("No Semantic Errors Found.")

    except (LexerError, SemanticError) as error:
        print("Semantic Analysis Failed!")
        print(error)
