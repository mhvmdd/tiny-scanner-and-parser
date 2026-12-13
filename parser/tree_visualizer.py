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


NODE_WIDTH = 100
NODE_HEIGHT = 36
X_GAP = 20
Y_GAP = 75
MARGIN = 40
FONT = ("Consolas", 10)


class VisualNode:
    """Small tree used only for drawing. It keeps the layout code simple."""

    def __init__(self, label, children=None):
        self.label = str(label)
        self.children = list(children or [])


def build_visual_tree(node):
    """Convert the project AST classes into a simple label/children tree."""
    if node is None:
        return None

    if isinstance(node, VisualNode):
        return node

    if isinstance(node, ProgramNode):
        return VisualNode(
            "program",
            [build_visual_tree(statement) for statement in node.statements],
        )

    if isinstance(node, AssignNode):
        return VisualNode(
            "assign",
            [
                VisualNode(node.identifier),
                build_visual_tree(node.expression),
            ],
        )

    if isinstance(node, ReadNode):
        return VisualNode("read", [VisualNode(node.identifier)])

    if isinstance(node, WriteNode):
        return VisualNode("write", [build_visual_tree(node.expression)])

    if isinstance(node, IfNode):
        children = [
            build_visual_tree(node.condition),
            VisualNode(
                "then",
                [build_visual_tree(statement) for statement in node.then_body],
            ),
        ]

        if node.else_body:
            children.append(
                VisualNode(
                    "else",
                    [
                        build_visual_tree(statement)
                        for statement in node.else_body
                    ],
                )
            )

        return VisualNode("if", children)

    if isinstance(node, RepeatNode):
        return VisualNode(
            "repeat",
            [
                VisualNode(
                    "body",
                    [build_visual_tree(statement) for statement in node.body],
                ),
                VisualNode("until", [build_visual_tree(node.condition)]),
            ],
        )

    if isinstance(node, BinaryOpNode):
        return VisualNode(
            node.operator,
            [
                build_visual_tree(node.left),
                build_visual_tree(node.right),
            ],
        )

    if isinstance(node, NumberNode):
        return VisualNode(node.value)

    if isinstance(node, IdentifierNode):
        return VisualNode(node.name)

    # Safe fallback for any extra node type added later.
    return VisualNode(str(node))


class TreeVisualizer(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent)

        self.controls = CanvasControls(self)
        self.controls.pack(fill=tk.BOTH, expand=True)
        self.canvas = self.controls.canvas

        self.root_node = None
        self.positions = {}
        self.next_leaf_x = 0

    def draw(self, ast_root):
        """Clear the canvas and draw a complete syntax tree."""
        self.root_node = ast_root

        # A fresh drawing always starts at 100% zoom.
        self.controls.reset_view()
        self.canvas.delete("all")

        visual_root = build_visual_tree(ast_root)
        if visual_root is None:
            self.controls.update_scroll_region()
            return

        self.positions = {}
        self.next_leaf_x = 0
        self._place(visual_root, 0)

        self._draw_edges(visual_root)
        self._draw_nodes(visual_root)

        self.controls.update_scroll_region()
        self.canvas.xview_moveto(0)
        self.canvas.yview_moveto(0)

    def _place(self, node, depth):
        """Put leaves side by side and centre every parent above its children."""
        if node.children:
            for child in node.children:
                self._place(child, depth + 1)

            first_x = self.positions[id(node.children[0])][0]
            last_x = self.positions[id(node.children[-1])][0]
            x = (first_x + last_x) / 2
        else:
            x = self.next_leaf_x
            self.next_leaf_x += NODE_WIDTH + X_GAP

        self.positions[id(node)] = (x, depth * Y_GAP)

    def _box(self, node):
        x, y = self.positions[id(node)]
        centre_x = MARGIN + x
        centre_y = MARGIN + y

        return (
            centre_x - NODE_WIDTH / 2,
            centre_y - NODE_HEIGHT / 2,
            centre_x + NODE_WIDTH / 2,
            centre_y + NODE_HEIGHT / 2,
        )

    def _draw_edges(self, node):
        parent_left, parent_top, parent_right, parent_bottom = self._box(node)
        parent_x = (parent_left + parent_right) / 2

        for child in node.children:
            child_left, child_top, child_right, child_bottom = self._box(child)
            child_x = (child_left + child_right) / 2

            self.canvas.create_line(
                parent_x,
                parent_bottom,
                child_x,
                child_top,
                fill="#94a3b8",
                width=1,
            )

            self._draw_edges(child)

    def _draw_nodes(self, node):
        left, top, right, bottom = self._box(node)
        fill = "#dbeafe" if node.children else "#fef3c7"

        self.canvas.create_rectangle(
            left,
            top,
            right,
            bottom,
            fill=fill,
            outline="#334155",
        )

        self.canvas.create_text(
            (left + right) / 2,
            (top + bottom) / 2,
            text=node.label,
            font=FONT,
            fill="#0f172a",
            width=NODE_WIDTH - 10,
        )

        for child in node.children:
            self._draw_nodes(child)
