from __future__ import annotations

from typing import Any

MfmNode = dict[str, Any]

_BLOCK_TYPES = {"quote", "search", "blockCode", "mathBlock", "center"}


def is_mfm_block(node: MfmNode) -> bool:
    return node["type"] in _BLOCK_TYPES


def QUOTE(children: list[MfmNode]) -> MfmNode:
    return {"type": "quote", "children": children}


def SEARCH(query: str, content: str) -> MfmNode:
    return {"type": "search", "props": {"query": query, "content": content}}


def CODE_BLOCK(code: str, lang: str | None) -> MfmNode:
    return {"type": "blockCode", "props": {"code": code, "lang": lang}}


def MATH_BLOCK(formula: str) -> MfmNode:
    return {"type": "mathBlock", "props": {"formula": formula}}


def CENTER(children: list[MfmNode]) -> MfmNode:
    return {"type": "center", "children": children}


def UNI_EMOJI(value: str) -> MfmNode:
    return {"type": "unicodeEmoji", "props": {"emoji": value}}


def EMOJI_CODE(name: str) -> MfmNode:
    return {"type": "emojiCode", "props": {"name": name}}


def BOLD(children: list[MfmNode]) -> MfmNode:
    return {"type": "bold", "children": children}


def SMALL(children: list[MfmNode]) -> MfmNode:
    return {"type": "small", "children": children}


def ITALIC(children: list[MfmNode]) -> MfmNode:
    return {"type": "italic", "children": children}


def STRIKE(children: list[MfmNode]) -> MfmNode:
    return {"type": "strike", "children": children}


def INLINE_CODE(code: str) -> MfmNode:
    return {"type": "inlineCode", "props": {"code": code}}


def MATH_INLINE(formula: str) -> MfmNode:
    return {"type": "mathInline", "props": {"formula": formula}}


def MENTION(username: str, host: str | None, acct: str) -> MfmNode:
    return {
        "type": "mention",
        "props": {"username": username, "host": host, "acct": acct},
    }


def HASHTAG(value: str) -> MfmNode:
    return {"type": "hashtag", "props": {"hashtag": value}}


def N_URL(value: str, brackets: bool | None = None) -> MfmNode:
    node = {"type": "url", "props": {"url": value}}
    if brackets:
        node["props"]["brackets"] = True
    return node


def LINK(silent: bool, url: str, children: list[MfmNode]) -> MfmNode:
    return {"type": "link", "props": {"silent": silent, "url": url}, "children": children}


def FN(name: str, args: dict[str, str | bool], children: list[MfmNode]) -> MfmNode:
    return {"type": "fn", "props": {"name": name, "args": args}, "children": children}


def PLAIN(text: str) -> MfmNode:
    return {"type": "plain", "children": [TEXT(text)]}


def TEXT(value: str) -> MfmNode:
    return {"type": "text", "props": {"text": value}}

