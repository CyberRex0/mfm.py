from __future__ import annotations

from collections.abc import Callable
from typing import Any

from mfmpy.node import MfmNode, TEXT, is_mfm_block


def _flatten_once(nodes: list[Any]) -> list[Any]:
    dest: list[Any] = []
    for node in nodes:
        if isinstance(node, list):
            dest.extend(node)
        else:
            dest.append(node)
    return dest


def merge_text(nodes: list[Any]) -> list[MfmNode]:
    dest: list[MfmNode] = []
    stored_chars: list[str] = []

    def generate_text() -> None:
        if stored_chars:
            dest.append(TEXT("".join(stored_chars)))
            stored_chars.clear()

    for node in _flatten_once(nodes):
        if isinstance(node, str):
            stored_chars.append(node)
        elif isinstance(node, dict) and node.get("type") == "text":
            stored_chars.append(node["props"]["text"])
        else:
            generate_text()
            dest.append(node)
    generate_text()
    return dest


def stringify_node(node: MfmNode) -> str:
    node_type = node["type"]
    if node_type == "quote":
        return "\n".join(f"> {line}" for line in stringify_tree(node["children"]).split("\n"))
    if node_type == "search":
        return node["props"]["content"]
    if node_type == "blockCode":
        lang = node["props"]["lang"] or ""
        return f"```{lang}\n{node['props']['code']}\n```"
    if node_type == "mathBlock":
        return f"\\[\n{node['props']['formula']}\n\\]"
    if node_type == "center":
        return f"<center>\n{stringify_tree(node['children'])}\n</center>"
    if node_type == "emojiCode":
        return f":{node['props']['name']}:"
    if node_type == "unicodeEmoji":
        return node["props"]["emoji"]
    if node_type == "bold":
        return f"**{stringify_tree(node['children'])}**"
    if node_type == "small":
        return f"<small>{stringify_tree(node['children'])}</small>"
    if node_type == "italic":
        return f"<i>{stringify_tree(node['children'])}</i>"
    if node_type == "strike":
        return f"~~{stringify_tree(node['children'])}~~"
    if node_type == "inlineCode":
        return f"`{node['props']['code']}`"
    if node_type == "mathInline":
        return f"\\({node['props']['formula']}\\)"
    if node_type == "mention":
        return node["props"]["acct"]
    if node_type == "hashtag":
        return f"#{node['props']['hashtag']}"
    if node_type == "url":
        if node["props"].get("brackets"):
            return f"<{node['props']['url']}>"
        return node["props"]["url"]
    if node_type == "link":
        prefix = "?" if node["props"]["silent"] else ""
        return f"{prefix}[{stringify_tree(node['children'])}]({node['props']['url']})"
    if node_type == "fn":
        fields = []
        for key, value in node["props"]["args"].items():
            fields.append(key if value is True else f"{key}={value}")
        args = "." + ",".join(fields) if fields else ""
        return f"$[{node['props']['name']}{args} {stringify_tree(node['children'])}]"
    if node_type == "plain":
        return f"<plain>\n{stringify_tree(node['children'])}\n</plain>"
    if node_type == "text":
        return node["props"]["text"]
    raise ValueError("unknown mfm node")


def stringify_tree(nodes: list[MfmNode]) -> str:
    dest: list[MfmNode] = []
    state = "none"
    for node in nodes:
        push_lf = True
        if is_mfm_block(node):
            if state == "none":
                push_lf = False
            state = "block"
        else:
            if state in ("none", "inline"):
                push_lf = False
            state = "inline"
        if push_lf:
            dest.append(TEXT("\n"))
        dest.append(node)
    return "".join(stringify_node(node) for node in dest)


def inspect_one(node: MfmNode, action: Callable[[MfmNode], None]) -> None:
    action(node)
    for child in node.get("children") or []:
        inspect_one(child, action)

