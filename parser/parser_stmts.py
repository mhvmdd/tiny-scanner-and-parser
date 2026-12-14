from scanner.tokens import TokenType
from parser.parser_exprs import parse_exp
from parser.ast_nodes import (
    AssignNode,
    ReadNode,
    WriteNode,
    IfNode,
    RepeatNode
)

try:
    from parser.parser_errors import ParserSyntaxError
except ImportError:
    ParserSyntaxError = SyntaxError


def error(parser, expected):
    token = parser.current_token()

    if token is None:
        raise ParserSyntaxError(
            f"Expected {expected}, but reached end of input"
        )

    raise ParserSyntaxError(
        f"Expected {expected}, but got "
        f"{token.value!r} ({token.type.name})"
    )

def parse_stmt_sequence(parser,stop_tokens=None):
    if stop_tokens is None:
        stop_tokens = set()

    statements = [parse_statement(parser)]

    while parser.match(TokenType.SEMICOLON):
        token =parser.current_token()

        if token is None or token.type in stop_tokens:
            error(parser, "a statement after semicolon")

        statements.append(parse_statement(parser))

 # Check for a missing semicolon
    token = parser.current_token()

    statement_starts = {
        TokenType.IDENTIFIER,
        TokenType.IF,
        TokenType.REPEAT,
        TokenType.READ,
        TokenType.WRITE
    }

    if token is not None and token.type in statement_starts:
        raise ParserSyntaxError(
            f"Missing semicolon before {token.value!r} "
            f"({token.type.name})."
        )  
    return statements

def parse_statement(parser):
    token = parser.current_token()
    if token is None:
        error(parser, "a statement")

    if token.type == TokenType.IDENTIFIER:
        return parse_assign_stmt(parser)
    elif token.type == TokenType.IF:
        return parse_if_stmt(parser)
    
    elif token.type == TokenType.REPEAT:
        return parse_repeat_stmt(parser)
    elif token.type == TokenType.READ:
        return parse_read_stmt(parser)
    elif token.type == TokenType.WRITE:
        return parse_write_stmt(parser)
    else:
        error(parser, "a statement")

def parse_assign_stmt(parser):
    identifier =parser.expect(TokenType.IDENTIFIER)
    parser.expect(TokenType.ASSIGN)
    expression = parse_exp(parser)
    return AssignNode(
        identifier=str(identifier.value),
        expression=expression
    )

def parse_if_stmt(parser):
    parser.expect(TokenType.IF)
    condition = parse_exp(parser)

    parser.expect(TokenType.THEN)
    then_part = parse_stmt_sequence(parser, {TokenType.ELSE, TokenType.END})

    else_part = []
    if parser.match(TokenType.ELSE):
        else_part = parse_stmt_sequence(parser, {TokenType.END})
    parser.expect(TokenType.END)

    return IfNode(
        condition=condition,
        then_body=then_part,
        else_body=else_part
    )
    
def parse_repeat_stmt(parser):
    parser.expect(TokenType.REPEAT)
    body = parse_stmt_sequence(parser, {TokenType.UNTIL})

    parser.expect(TokenType.UNTIL)
    condition =parse_exp(parser)

    return RepeatNode(
        body=body,
        condition=condition
    )   
    
def parse_read_stmt(parser):
    parser.expect(TokenType.READ)
    identifier = parser.expect(TokenType.IDENTIFIER)
    
    return ReadNode(
        identifier=str(identifier.value)
    )
    
def parse_write_stmt(parser):
    parser.expect(TokenType.WRITE)
    expression = parse_exp(parser)
    return WriteNode(
        expression=expression
    )
    