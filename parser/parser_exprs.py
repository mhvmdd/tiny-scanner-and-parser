from scanner.tokens import TokenType

from parser.ast_nodes import (
    BinaryOpNode,
    IdentifierNode,
    NumberNode,
)

# Member 4's parser_errors.py.
# Until it is added, a normal SyntaxError is used.
try:
    from parser.parser_errors import ParserSyntaxError
except ImportError:
    ParserSyntaxError = SyntaxError


def error(parser, expected):
    """Make a clear expected-vs-actual error message."""
    token = parser.current_token()

    if token is None:
        raise ParserSyntaxError(
            f"Expected {expected}, but reached end of input"
        )

    raise ParserSyntaxError(
        f"Expected {expected}, but got "
        f"{token.value!r} ({token.type.name})"
    )


def take(parser, expected_type):
    """Take the current token when its type is the expected one."""
    token = parser.current_token()

    if token is None or token.type != expected_type:
        error(parser, expected_type.name)

    parser.advance()
    return token


def parse_exp(parser):
    """exp = simple_exp, [ comparison_op, simple_exp ] ;"""
    left = parse_simple_exp(parser)
    token = parser.current_token()

    if token is not None and token.type in (
        TokenType.LESSTHAN,
        TokenType.EQUAL,
    ):
        operator = str(token.value)
        parser.advance()
        right = parse_simple_exp(parser)
        left = BinaryOpNode(operator, left, right)

    return left


def parse_simple_exp(parser):
    """simple_exp = term, { addop, term } ;"""
    left = parse_term(parser)

    while True:
        token = parser.current_token()

        if token is None or token.type not in (
            TokenType.PLUS,
            TokenType.MINUS,
        ):
            break

        operator = str(token.value)
        parser.advance()
        right = parse_term(parser)
        left = BinaryOpNode(operator, left, right)

    return left


def parse_term(parser):
    """term = factor, { mulop, factor } ;"""
    left = parse_factor(parser)

    while True:
        token = parser.current_token()

        if token is None or token.type not in (
            TokenType.MULT,
            TokenType.DIV,
        ):
            break

        operator = str(token.value)
        parser.advance()
        right = parse_factor(parser)
        left = BinaryOpNode(operator, left, right)

    return left


def parse_factor(parser):
    """factor = "(" , exp , ")" | number | identifier ;"""
    token = parser.current_token()

    if token is None:
        error(parser, "NUMBER, IDENTIFIER or (")

    if token.type == TokenType.OPENBRACKET:
        parser.advance()
        node = parse_exp(parser)
        parser.expect(TokenType.CLOSEDBRACKET)
        return node

    if token.type == TokenType.NUMBER:
        parser.advance()
        return NumberNode(str(token.value))

    if token.type == TokenType.IDENTIFIER:
        parser.advance()
        return IdentifierNode(str(token.value))

    error(parser, "NUMBER, IDENTIFIER or (")
    return None
