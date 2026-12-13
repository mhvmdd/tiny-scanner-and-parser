class ParserError(Exception):

    TITLES = {
        "syntax": "Syntax Error",
        "token": "Input / Token Error",
        "input": "Input Error",
        "file": "File Error",
    }

    def __init__(self, message, kind="syntax"):
        super().__init__(message)
        self.kind = kind

    def get_title(self):
        return self.TITLES[self.kind]

    #  File Input Errors 
    def no_file_selected():
        return ParserError(
            "No file was selected. Please select a file to parse.",
            "file"
        )

    def invalid_file(filename):
        return ParserError(
            f"Invalid file: '{filename}'. Please select a valid file.",
            "file"
        )

    def empty_input():
        return ParserError(
            "Input is empty. Paste input or load a file first.",
            "input"
        )

    # Token List Errors 
    def token_format(line_number, detail):
        return ParserError(
            f"Line {line_number}: {detail}",
            "token"
        )

    def no_tokens():
        return ParserError(
            "No tokens found in input.",
            "token"
        )

    # Syntax Errors
    def expected(expected, token):
        if token is None:
            return ParserError(
                f"Expected {expected}, but reached end of input."
            )

        return ParserError(
            f"Expected {expected}, but got "
            f"{token.value!r} ({token.type.name})"
        )

    def unexpected(token):
        return ParserError(
            f"Unexpected token: {token.value} ({token.type.name})"
        )