## PySquared

PySquared is a Python interpreter written in Python itself just for fun and educational purposes.

## Usage

1. Clone this repo, also install another Python runtime if you have not already.
2. Run this in your console to run your Python file:
```sh
python pysquared.py path/to/file.py
```

## What it supports

PySquared implements a small subset of Python. The goal is that any program that runs in PySquared also runs in normal Python with the same output.

* Data types: ints, booleans (`True` and `False`), and single-line strings with the escapes `\n`, `\t`, `\r`, `\\`, `\"`, `\'`.
* Conditionals: `if` and `else`.
* Loops: `while`.
* Functions: `def` and `return`, including recursion, nested functions, and closures.
* Operators: `+`, `-`, `*`, `//`, `==`, `<`, `>`, `=`, including negative numbers and chained comparisons like `1 < x < 10`.
* Built-in functions: `print`, without options like `sep` or `end`.
* Comments, and calls or expressions split over several lines inside parentheses.

## Example

There is a small example in `test.py` which you can run with:
```sh
python pysquared.py test.py
```

## Copyright and License

Copyright © 2025 Nguyen Phu Minh.

This project is licensed under the MIT license.
