import sys
from pathlib import Path

SAMPLES_DIR = Path(__file__).resolve().parent / "parser_test_samples"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from parser.parser import Parser
from parser.parser_errors import ParserInputError, ParserSyntaxError, read_input_file
from parser.token_stream import TokenStream
from scanner.errors import ScannerError, check_source, scan_text

VALID_FILES = [
    "valid_simple.tiny",
    "valid_factorial.tiny",
    "valid_if_else_expr.tiny",
    "valid_tokens_if.txt",
    "valid_tokens_repeat.txt",
]

INVALID_FILES = [
    "invalid_missing_end.tiny",
    "invalid_missing_until.tiny",
    "invalid_trailing_token.tiny",
    "invalid_unmatched_paren.tiny",
    "invalid_tokens_missing_then.txt",
    "invalid_tokens_bad_assign.txt",
]

ERROR_FILES = [
    "error_empty.txt",
    "error_whitespace.tiny",
    "error_malformed_token_no_comma.txt",
    "error_unknown_token_type.txt",
    "error_scanner_unclosed_comment.tiny",
]


def parse_file(filename):
    path = SAMPLES_DIR / filename
    text = read_input_file(str(path))
    if path.suffix == ".tiny":
        problem = check_source(text, str(path))
        if problem is not None:
            raise problem[0]
        tokens = scan_text(text)
    else:
        tokens = TokenStream.from_text(text)
    return Parser(tokens).parse()


passed = 0
total = len(VALID_FILES) + len(INVALID_FILES) + len(ERROR_FILES)

for name in VALID_FILES:
    try:
        parse_file(name)
        print(f"PASS  {name}")
        passed += 1
    except Exception as err:
        print(f"FAIL  {name}: {err}")

for name in INVALID_FILES:
    try:
        parse_file(name)
        print(f"FAIL  {name}: expected syntax error")
    except (SyntaxError, ParserSyntaxError) as err:
        print(f"PASS  {name}: {err}")
        passed += 1

for name in ERROR_FILES:
    try:
        parse_file(name)
        print(f"FAIL  {name}: expected input/scanner error")
    except (ParserInputError, ParserSyntaxError, ScannerError, ValueError) as err:
        print(f"PASS  {name}: {err}")
        passed += 1

print(f"\n{passed}/{total} tests passed.")
