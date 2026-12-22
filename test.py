print(1 + 1 + 1 + 1)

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
