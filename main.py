
import os
import sys

from parser.parser import Parser
from parser.token_stream import TokenStream
from parser.tree_visualizer import build_visual_tree
from scanner.errors import check_source, scan_text


USAGE = "Usage: python main.py <file.tiny | file.txt>"


def read_text(path):
    # utf-8-sig also accepts normal UTF-8 files without a BOM.
    with open(path, "r", encoding="utf-8-sig") as file:
        return file.read()


def load_tokens(path):
    """Load tokens from a .tiny source file or from a token-list .txt file."""
    text = read_text(path)

    if path.lower().endswith(".tiny"):
        problem = check_source(text, path)

        if problem is not None:
            error, _position = problem
            raise error

        # scan_text runs the scanner and fixes keyword case.
        return scan_text(text)

    # Member 1's TokenStream reads the "value, TYPE" text format.
    return TokenStream.from_text(text)


def print_tree(node, indent=0):
    print("  " * indent + node.label)

    for child in node.children:
        print_tree(child, indent + 1)


def main():
    if len(sys.argv) != 2:
        print(USAGE)
        return 0

    path = sys.argv[1]

    if not os.path.isfile(path):
        print(f"File not found: {path}")
        return 1

    try:
        tokens = load_tokens(path)
        ast_root = Parser(tokens).parse()
    except Exception as error:
        print("Rejected")
        print(error)
        return 1

    print("Accepted")
    print()
    print_tree(build_visual_tree(ast_root))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
