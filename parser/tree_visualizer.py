import tkinter as tk

from parser.ast_nodes import (
    AssignNode,
    BinaryOpNode,
    IdentifierNode,
    IfNode,
    NumberNode,
    ProgramNode,
    ReadNode,
    RepeatNode,
    WriteNode,
)
from parser.canvas_controls import CanvasControls


# ---------------------------------------------------------------- layout size
NODE_W = 96          # width of every node (rectangle or ellipse)
NODE_H = 48          # height of every node
CHAIN_GAP = 40       # horizontal gap between statements of the same sequence
GROUP_GAP = 24       # horizontal gap between different child groups
Y_GAP = 85           # vertical distance between levels
MARGIN = 40

# ---------------------------------------------------------------------- style
FONT = ("Consolas", 9)
EDGE = "#94a3b8"
TEXT = "#0f172a"
OUTLINE = "#334155"
PARENT_FILL = "#dbeafe"   # node that has children
LEAF_FILL = "#fef3c7"     # node without children


class VisualNode:
    """
    Node used only for drawing.

    kind   : "stmt" (drawn as rectangle) or "expr" (drawn as ellipse)
    title  : first line of the label   (assign, op, id, const ...)
    value  : second line, shown in brackets (fact, <, 0 ...) or None
    groups : list of child groups. Each group is a list of VisualNodes that
             are drawn side by side and joined by a horizontal line
             (a statement sequence). Single children are a group of one.
    """

    def __init__(self, kind, title, value=None, groups=None):
        self.kind = kind
        self.title = str(title)
        self.value = None if value is None else str(value)
        self.groups = [g for g in (groups or []) if g]

        # filled in by the layout code
        self.block_w = 0
        self.rel_x = 0
        self.child_off = 0
        self.group_widths = []
        self.x = 0
        self.y = 0

    @property
    def label(self):
        """One-line label (used by the text tree in main.py)."""
        if self.value is None:
            return self.title
        return f"{self.title} ({self.value})"

    @property
    def canvas_label(self):
        """Two-line label used when drawing on the canvas."""
        if self.value is None:
            return self.title
        return f"{self.title}\n({self.value})"

    @property
    def children(self):
        """All child nodes in order (kept so the text printer still works)."""
        return [member for group in self.groups for member in group]


# ------------------------------------------------------- AST -> visual nodes
def _seq(statements):
    return [build_visual_tree(s) for s in (statements or [])]


def build_visual_tree(node):
    """Convert one project AST node into a VisualNode."""
    if node is None:
        return None

    if isinstance(node, VisualNode):
        return node

    if isinstance(node, ProgramNode):
        return VisualNode("stmt", "program", None, [_seq(node.statements)])

    if isinstance(node, AssignNode):
        return VisualNode(
            "stmt", "assign", node.identifier,
            [[build_visual_tree(node.expression)]],
        )

    if isinstance(node, ReadNode):
        return VisualNode("stmt", "read", node.identifier)

    if isinstance(node, WriteNode):
        return VisualNode(
            "stmt", "write", None, [[build_visual_tree(node.expression)]]
        )

    if isinstance(node, IfNode):
        return VisualNode(
            "stmt", "if", None,
            [
                [build_visual_tree(node.condition)],
                _seq(node.then_body),
                _seq(node.else_body) if node.else_body else [],
            ],
        )

    if isinstance(node, RepeatNode):
        return VisualNode(
            "stmt", "repeat", None,
            [_seq(node.body), [build_visual_tree(node.condition)]],
        )

    if isinstance(node, BinaryOpNode):
        return VisualNode(
            "expr", "op", node.operator,
            [[build_visual_tree(node.left)], [build_visual_tree(node.right)]],
        )

    if isinstance(node, NumberNode):
        return VisualNode("expr", "const", node.value)

    if isinstance(node, IdentifierNode):
        return VisualNode("expr", "id", node.name)

    # Safe fallback for any extra node type added later.
    return VisualNode("expr", str(node))


def build_visual_chain(ast_root):
    """Top level statements of the program, as one horizontal chain."""
    if isinstance(ast_root, ProgramNode):
        return _seq(ast_root.statements)
    visual = build_visual_tree(ast_root)
    return [visual] if visual else []


# --------------------------------------------------------------------- layout
def measure(node):
    """Bottom-up pass: work out how wide the node's whole block is."""
    node.group_widths = []
    for group in node.groups:
        width = 0
        for member in group:
            measure(member)
            width += member.block_w
        width += CHAIN_GAP * (len(group) - 1)
        node.group_widths.append(width)

    if node.groups:
        children_w = sum(node.group_widths) + GROUP_GAP * (len(node.groups) - 1)
    else:
        children_w = 0

    node.block_w = max(NODE_W, children_w)
    node.child_off = (node.block_w - children_w) / 2

    if node.groups:
        # centre the node above the first node of each child group
        head_centres = []
        cursor = node.child_off
        for group, width in zip(node.groups, node.group_widths):
            head_centres.append(cursor + group[0].rel_x)
            cursor += width + GROUP_GAP
        node.rel_x = sum(head_centres) / len(head_centres)
    else:
        node.rel_x = node.block_w / 2


def place(node, left, depth):
    """Top-down pass: turn the relative positions into absolute ones."""
    node.x = left + node.rel_x
    node.y = depth * Y_GAP

    cursor = left + node.child_off
    for group, width in zip(node.groups, node.group_widths):
        x = cursor
        for member in group:
            place(member, x, depth + 1)
            x += member.block_w + CHAIN_GAP
        cursor += width + GROUP_GAP


def layout_chain(chain):
    x = 0
    for node in chain:
        measure(node)
        place(node, x, 0)
        x += node.block_w + CHAIN_GAP


# -------------------------------------------------------------------- widget
class TreeVisualizer(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent)

        self.controls = CanvasControls(self)
        self.controls.pack(fill=tk.BOTH, expand=True)
        self.canvas = self.controls.canvas

        self.root_node = None

    def draw(self, ast_root):
        """Clear the canvas and draw a complete syntax tree."""
        self.root_node = ast_root

        # A fresh drawing always starts at 100% zoom.
        self.controls.reset_view()
        self.canvas.delete("all")

        chain = build_visual_chain(ast_root)
        if not chain:
            self.controls.update_scroll_region()
            return

        layout_chain(chain)

        self._draw_edges(chain)
        self._draw_nodes(chain)

        self.controls.update_scroll_region()
        self.canvas.xview_moveto(0)
        self.canvas.yview_moveto(0)

    # ------------------------------------------------------------- drawing
    def _cx(self, node):
        return MARGIN + node.x

    def _cy(self, node):
        return MARGIN + NODE_H / 2 + node.y

    def _line(self, x1, y1, x2, y2):
        self.canvas.create_line(x1, y1, x2, y2, fill=EDGE, width=1.5)

    def _draw_edges(self, chain):
        # statements of one sequence: horizontal line between neighbours
        for current, nxt in zip(chain, chain[1:]):
            self._line(
                self._cx(current) + NODE_W / 2, self._cy(current),
                self._cx(nxt) - NODE_W / 2, self._cy(nxt),
            )

        for node in chain:
            for group in node.groups:
                head = group[0]
                # parent -> first node of the group
                self._line(
                    self._cx(node), self._cy(node) + NODE_H / 2,
                    self._cx(head), self._cy(head) - NODE_H / 2,
                )
                self._draw_edges(group)

    def _draw_nodes(self, chain):
        for node in chain:
            cx, cy = self._cx(node), self._cy(node)
            box = (cx - NODE_W / 2, cy - NODE_H / 2,
                   cx + NODE_W / 2, cy + NODE_H / 2)

            fill = PARENT_FILL if node.groups else LEAF_FILL

            if node.kind == "stmt":
                self.canvas.create_rectangle(
                    *box, fill=fill, outline=OUTLINE
                )
            else:
                self.canvas.create_oval(
                    *box, fill=fill, outline=OUTLINE
                )

            self.canvas.create_text(
                cx, cy, text=node.canvas_label, font=FONT, fill=TEXT,
                justify="center", width=NODE_W - 10,
            )

            for group in node.groups:
                self._draw_nodes(group)
