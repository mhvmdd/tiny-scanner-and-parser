from scanner.tokens import TokenType
from parser.token_stream import TokenStream
from parser.ast_nodes import ProgramNode
from parser.parser_stmts import parse_stmt_sequence
from parser.parser_errors import ParserSyntaxError
class Parser:
    def __init__(self, tokens):
        if isinstance(tokens, TokenStream):
            self.stream = tokens

        elif tokens and isinstance(tokens[0], (tuple, list)):
            self.stream = TokenStream.from_pairs(tokens)

        else:
            self.stream = TokenStream(tokens)

    #Get token
    def current_token(self):
        return self.stream.peek()

    #Advance to the next token
    def advance(self):
         return self.stream.advance()

    #check token matches expected type
    def match(self, expected_type):
         token = self.stream.match(expected_type)
         return token is not None

    def expect(self, expected_type :TokenType):
        token = self.current_token()

        if token is None or token.type != expected_type:
            raise ParserSyntaxError.expected(expected_type.name, token)

        return self.advance()

    def parse(self):
        statements = parse_stmt_sequence(self)

        if not self.stream.is_at_end():
            token = self.current_token()

            raise ParserSyntaxError.trailing(token)

        return ProgramNode(statements = statements)
    
