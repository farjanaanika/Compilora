from Java_compiler.pipeline import JavaCompiler

source = """
public class Test {
    public static void main(String[] args) {
        age = 20;
        System.out.println(age);
    }
}
"""

compiler = JavaCompiler()
compiler.compile(source)