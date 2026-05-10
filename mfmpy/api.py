from __future__ import annotations

from collections.abc import Callable

from mfmpy.internal.parser import full_parser, simple_parser
from mfmpy.internal.util import inspect_one, stringify_node, stringify_tree
from mfmpy.node import MfmNode


def parse(input: str, nest_limit: int | None = None) -> list[MfmNode]:
    return full_parser(input, nest_limit)


def parse_simple(input: str) -> list[MfmNode]:
    return simple_parser(input)


def to_string(node: MfmNode | list[MfmNode]) -> str:
    if isinstance(node, list):
        return stringify_tree(node)
    return stringify_node(node)


def inspect(node: MfmNode | list[MfmNode], action: Callable[[MfmNode], None]) -> None:
    if isinstance(node, list):
        for child in node:
            inspect_one(child, action)
    else:
        inspect_one(node, action)


def extract(nodes: list[MfmNode], predicate: Callable[[MfmNode], bool]) -> list[MfmNode]:
    dest: list[MfmNode] = []

    def visit(node: MfmNode) -> None:
        if predicate(node):
            dest.append(node)

    inspect(nodes, visit)
    return dest


parseSimple = parse_simple
toString = to_string

