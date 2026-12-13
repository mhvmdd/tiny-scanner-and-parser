import os
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from parser.parser import Parser
from parser.token_stream import TokenStream
from parser.tree_visualizer import TreeVisualizer
from scanner.errors import ScannerError, check_source, fix_case
from scanner.input_reader import InputReader
from scanner.scanner import Scanner


class TinyParserUI(tk.Frame):
    MODE_TOKEN_LIST = "Token List"
    MODE_TINY_SOURCE = "TINY Source"

    STATUS_STYLES = {
        "idle": ("Status: Ready", "#e9ecef", "#343a40"),
        "accepted": ("Status: Accepted", "#d4edda", "#155724"),
        "rejected": ("Status: Rejected", "#f8d7da", "#721c24"),
    }

    def __init__(self, parent):
        super().__init__(parent)
        self.tokens_list = []
        self.tree_widget = None

        self._build_toolbar()
        self._build_status_bar()
        self._build_main_panes()

        self.on_mode_change()
        self.set_status("idle")

   
    def _build_toolbar(self):
        toolbar = tk.Frame(self, pady=4, padx=6)
        toolbar.pack(fill=tk.X)

        self.open_btn = tk.Button(toolbar, text="Load Token File", command=self.open_file)
        self.open_btn.pack(side=tk.LEFT, padx=2)

        self.action_btn = tk.Button(toolbar, text="Parse", command=self.run_action)
        self.action_btn.pack(side=tk.LEFT, padx=2)

        tk.Button(toolbar, text="Clear", command=self.clear).pack(side=tk.LEFT, padx=2)

        tk.Label(toolbar, text="Mode:").pack(side=tk.LEFT, padx=(12, 2))
        self.mode_var = tk.StringVar(value=self.MODE_TOKEN_LIST)
        self.mode_combo = ttk.Combobox(
            toolbar,
            width=14,
            state="readonly",
            textvariable=self.mode_var,
            values=(self.MODE_TOKEN_LIST, self.MODE_TINY_SOURCE),
        )
        self.mode_combo.pack(side=tk.LEFT, padx=2)
        self.mode_combo.bind("<<ComboboxSelected>>", self.on_mode_change)

    def _build_status_bar(self):
        self.status_label = tk.Label(
            self,
            text="Status: Ready",
            anchor=tk.W,
            padx=10,
            pady=5,
            font=("TkDefaultFont", 10, "bold"),
            relief=tk.GROOVE,
        )
        self.status_label.pack(fill=tk.X, padx=6, pady=(0, 4))

    def _build_main_panes(self):
        paned = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=6, pady=(0, 6))

        # input editor
        input_frame = tk.Frame(paned)
        self.input_label = tk.Label(input_frame, text="Token List (tokenvalue, tokentype):")
        self.input_label.pack(anchor=tk.W, pady=(0, 2))

        text_container = tk.Frame(input_frame)
        text_container.pack(fill=tk.BOTH, expand=True)

        input_scroll = tk.Scrollbar(text_container, orient=tk.VERTICAL)
        self.input_text = tk.Text(
            text_container,
            width=36,
            wrap=tk.NONE,
            yscrollcommand=input_scroll.set,
        )
        input_scroll.config(command=self.input_text.yview)

        input_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.input_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # syntax tree canvas container
        tree_outer = tk.Frame(paned)
        tk.Label(tree_outer, text="Syntax Tree:").pack(anchor=tk.W, pady=(0, 2))

        self.tree_container = tk.Frame(tree_outer, bg="#ffffff", relief=tk.SUNKEN, bd=1)
        self.tree_container.pack(fill=tk.BOTH, expand=True)

        self.tree_placeholder = tk.Label(
            self.tree_container,
            text="Syntax tree will appear here after parsing.",
            bg="#ffffff",
            fg="#6c757d",
        )
        self.tree_placeholder.pack(expand=True)

        paned.add(input_frame, weight=1)
        paned.add(tree_outer, weight=2)

    
    def set_status(self, state, detail=""):
        base_text, bg, fg = self.STATUS_STYLES[state]
        text = f"{base_text} — {detail}" if detail else base_text
        self.status_label.config(text=text, bg=bg, fg=fg)

    def clear_tree(self):
        if self.tree_widget is not None:
            self.tree_widget.destroy()
            self.tree_widget = None
        if not self.tree_placeholder.winfo_ismapped():
            self.tree_placeholder.pack(expand=True)

    def clear(self):
        self.input_text.delete("1.0", tk.END)
        self.tokens_list = []
        self.clear_tree()
        self.set_status("idle")

    def on_mode_change(self, event=None):
        if event is not None:
            self.clear()

        if self.mode_var.get() == self.MODE_TOKEN_LIST:
            self.open_btn.config(text="Load Token File")
            self.action_btn.config(text="Parse")
            self.input_label.config(text="Token List (tokenvalue, tokentype):")
        else:
            self.open_btn.config(text="Open .tiny File")
            self.action_btn.config(text="Scan & Parse")
            self.input_label.config(text="TINY Source Code:")

    
    def open_file(self):
        if self.mode_var.get() == self.MODE_TOKEN_LIST:
            filetypes = [("Text files", "*.txt"), ("All files", "*.*")]
        else:
            filetypes = [("Tiny files", "*.tiny"), ("All files", "*.*")]

        path = filedialog.askopenfilename(filetypes=filetypes)
        if not path:
            messagebox.showerror("Error", "No file selected.")
            return

        if not os.path.isfile(path):
            messagebox.showerror("Error", f"Invalid file path:\n{path}")
            return

        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
        except (OSError, UnicodeDecodeError) as e:
            messagebox.showerror("File Error", f"Could not read file:\n{e}")
            return

        self.input_text.delete("1.0", tk.END)
        self.input_text.insert("1.0", content)
        self.clear_tree()
        self.set_status("idle")

    def run_action(self):
        text = self.input_text.get("1.0", "end-1c")
        if not text.strip():
            self._handle_error(
                "Input is empty. Paste input or load a file first.",
                title="Input Error",
            )
            return

        if self.mode_var.get() == self.MODE_TOKEN_LIST:
            self.parse_token_list(text)
        else:
            self.scan_and_parse(text)

    def parse_token_list(self, text):
        try:
            tokens = self._parse_token_text(text)
            if not tokens:
                raise ValueError("No tokens found in input.")
            self.tokens_list = tokens
            ast_root = self._parse_tokens(tokens)
        except Exception as e:
            self._handle_error(e)
            return

        self._on_parse_success(ast_root)

    def scan_and_parse(self, text):
        try:
            tokens = self._scan_source(text)
            if not tokens:
                raise ValueError("No tokens found in input.")
            self.tokens_list = tokens
            ast_root = self._parse_tokens(tokens)
        except Exception as e:
            self._handle_error(e)
            return

        self._on_parse_success(ast_root)

    
    def _scan_source(self, text):
        found = check_source(text, "<input>")
        if found is not None:
            err, _pos = found
            raise err

        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".tiny", encoding="utf-8", newline="", delete=False
            ) as tmp:
                tmp.write(text)
                tmp_path = tmp.name

            reader = InputReader(tmp_path)
            scanner = Scanner(reader)
            tokens = []
            while True:
                token = scanner.get_token()
                if token is None:
                    break
                fix_case([token])
                tokens.append(token)
            return tokens
        finally:
            if tmp_path and os.path.exists(tmp_path):
                os.remove(tmp_path)

    def _parse_token_text(self, text):
        return TokenStream.from_text(text).tokens

    def _parse_tokens(self, tokens):
        return Parser(tokens).parse()

    def _render_tree(self, ast_root):
        self.clear_tree()
        self.tree_placeholder.pack_forget()
        self.tree_widget = TreeVisualizer(self.tree_container)
        self.tree_widget.pack(fill=tk.BOTH, expand=True)
        self.tree_widget.draw(ast_root)

    def _on_parse_success(self, ast_root):
        self.set_status("accepted")
        self._render_tree(ast_root)

    def _handle_error(self, err, title=None):
        self.clear_tree()
        msg = str(err)

        if title is None:
            if isinstance(err, ScannerError):
                title = "Scanner Error"
            elif isinstance(err, SyntaxError):
                title = "Syntax Error"
            elif isinstance(err, ValueError):
                title = "Input / Token Error"
            else:
                title = "Parser Error"

        self.set_status("rejected", msg)
        # TODO replace with parser_errors.py error dialog once pushed.
        messagebox.showerror(title, msg)
