import os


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
        return self.TITLES.get(self.kind, "Error")

    # File Input Errors

    @staticmethod
    def no_file_selected():
        return ParserError(
            "No file was selected. Please select a file to parse.",
            "file",
        )

    @staticmethod
    def invalid_file(filename):
        return ParserError(
            f"Invalid file: '{filename}'. Please select a valid file.",
            "file",
        )

    @staticmethod
    def unreadable_file(filename, reason):
        return ParserError(f"Cannot read '{filename}': {reason}", "file")

    @staticmethod
    def empty_input():
        return ParserError(
            "Input is empty. Paste input or load a file first.",
            "input",
        )

    # Token List Errors

    @staticmethod
    def token_format(line_number, detail):
        return ParserError(f"Line {line_number}: {detail}", "token")

    @staticmethod
    def no_tokens():
        return ParserError("No tokens found in input.", "token")

    #  Syntax Errors 

    @staticmethod
    def expected(expected, token):
        if token is None:
            return ParserError(f"Expected {expected}, but reached end of input.")
        return ParserError(
            f"Expected {expected}, but got {token.value!r} ({token.type.name})"
        )

    @staticmethod
    def trailing(token):
        return ParserError(
            f"Unexpected token: {token.value!r} ({token.type.name})"
        )


#  Validation Helpers

def validate_file_selection(path):
    if not path:
        raise ParserError.no_file_selected()
    return path


def validate_input(text):
    if text is None or not text.strip():
        raise ParserError.empty_input()
    return text


def read_input_file(path):
    validate_file_selection(path)
    if not os.path.isfile(path):
        raise ParserError.invalid_file(path)
    try:
        with open(path, encoding="utf-8-sig") as f:
            text = f.read()
    except UnicodeDecodeError as e:
        raise ParserError.unreadable_file(path, "not a UTF-8 text file.") from e
    except OSError as e:
        raise ParserError.unreadable_file(path, e.strerror or str(e)) from e
    return validate_input(text)



# GUI Error Dialog 
def show_error_dialog(err, parent=None):
    from tkinter import messagebox

    try:
        from scanner.errors import ScannerError
    except ImportError:
        ScannerError = ()

    if isinstance(err, (ParserError, ParserSyntaxError)):
        title, message = err.get_title(), str(err)
    elif isinstance(err, ScannerError):
        title, message = "Scanner Error", str(err)
    elif isinstance(err, SyntaxError):
        title, message = "Syntax Error", str(err)
    elif isinstance(err, ValueError):
        title, message = "Input / Token Error", str(err)
    else:
        title, message = "Unexpected Error", f"{type(err).__name__}: {err}"

    options = {"parent": parent} if parent is not None else {}
    messagebox.showerror(title, message, **options)