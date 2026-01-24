from pysquared import PySquared

code = """
def add(a, b):
    return a + b

def fibonacci(n):
    if n < 2:
        return n
    else:
        return fibonacci(n - 1) + fibonacci(n - 2)

x = 10
y = 20
result = add(x, y)
print(result)

if result > 25:
    print("Big number")
else:
    print("Small number")

i = 0
while i < 5:
    print(i)
    i = i + 1

print("Fibonacci of 10:")
print(fibonacci(10))
"""

runtime = PySquared()
tokens = runtime.tokenize(code)
ast = runtime.parse(tokens)
runtime.interpret(ast)
