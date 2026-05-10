from __future__ import annotations

import re
import unicodedata
from typing import Any

from mfmpy import node as M
from mfmpy.internal import core as P
from mfmpy.internal.util import merge_text

try:
    import emoji as _emoji
except Exception:  # pragma: no cover - fallback keeps the parser usable without extras.
    _emoji = None


space = P.regexp(r"[\u0020\u3000\t]")
alpha_and_num = P.regexp(r"[a-z0-9]", re.I)
new_line = P.alt([P.crlf, P.cr, P.lf])
_ALNUM_AT_END = re.compile(r"[a-z0-9]$", re.I)


def _is_emoji_char(ch: str) -> bool:
    if _emoji is not None and ch in getattr(_emoji, "EMOJI_DATA", {}):
        return True
    cp = ord(ch)
    return (
        0x1F000 <= cp <= 0x1FAFF
        or 0x2600 <= cp <= 0x27BF
        or cp in (0x00A9, 0x00AE, 0x3030, 0x303D, 0x3297, 0x3299)
    )


def _emoji_at(input: str, index: int) -> str | None:
    if index >= len(input):
        return None
    if input[index] == "\ufe0f":
        return "\ufe0f"
    if index + 2 < len(input) and input[index + 1] == "\ufe0f" and input[index + 2] == "\u20e3":
        if input[index].isdigit() or input[index] in "#*":
            return input[index : index + 3]
    if not _is_emoji_char(input[index]):
        return None
    end = index + 1
    if end < len(input) and input[end] == "\ufe0f":
        end += 1
    if end < len(input) and input[end] == "\u20e3":
        end += 1
    while end < len(input):
        if input[end] == "\u200d" and end + 1 < len(input) and _is_emoji_char(input[end + 1]):
            end += 2
            if end < len(input) and input[end] == "\ufe0f":
                end += 1
            continue
        break
    return input[index:end]


def seq_or_text(*parsers: P.Parser) -> P.Parser:
    def parse(input: str, index: int, state: P.State) -> P.Result:
        accum: list[Any] = []
        latest_index = index
        for parser in parsers:
            result = parser.handler(input, latest_index, state)
            if not result.success:
                if latest_index == index:
                    return P.failure()
                return P.success(latest_index, input[index:latest_index])
            accum.append(result.value)
            latest_index = result.index
        return P.success(latest_index, accum)

    return P.Parser(parse)


not_link_label = P.Parser(
    lambda _input, index, state: P.success(index, None)
    if not state.get("linkLabel")
    else P.failure()
)

nestable = P.Parser(
    lambda _input, index, state: P.success(index, None)
    if state["depth"] < state["nestLimit"]
    else P.failure()
)


def nest(parser: P.Parser, fallback: P.Parser | None = None) -> P.Parser:
    inner = P.alt([P.seq(nestable, parser).select(1), fallback or P.char])

    def parse(input: str, index: int, state: P.State) -> P.Result:
        state["depth"] += 1
        try:
            return inner.handler(input, index, state)
        finally:
            state["depth"] -= 1

    return P.Parser(parse)


def _full_parser(r: dict[str, P.Parser]) -> P.Parser:
    return r["full"].many(0)


def _simple_parser(r: dict[str, P.Parser]) -> P.Parser:
    return r["simple"].many(0)


def _full(r: dict[str, P.Parser]) -> P.Parser:
    return P.alt(
        [
            r["unicodeEmoji"],
            r["centerTag"],
            r["smallTag"],
            r["plainTag"],
            r["boldTag"],
            r["italicTag"],
            r["strikeTag"],
            r["urlAlt"],
            r["big"],
            r["boldAsta"],
            r["italicAsta"],
            r["boldUnder"],
            r["italicUnder"],
            r["codeBlock"],
            r["inlineCode"],
            r["quote"],
            r["mathBlock"],
            r["mathInline"],
            r["strikeWave"],
            r["fn"],
            r["mention"],
            r["hashtag"],
            r["emojiCode"],
            r["link"],
            r["url"],
            r["search"],
            r["text"],
        ]
    )


def _simple(r: dict[str, P.Parser]) -> P.Parser:
    return P.alt([r["unicodeEmoji"], r["emojiCode"], r["plainTag"], r["text"]])


def _inline(r: dict[str, P.Parser]) -> P.Parser:
    return P.alt(
        [
            r["unicodeEmoji"],
            r["smallTag"],
            r["plainTag"],
            r["boldTag"],
            r["italicTag"],
            r["strikeTag"],
            r["urlAlt"],
            r["big"],
            r["boldAsta"],
            r["italicAsta"],
            r["boldUnder"],
            r["italicUnder"],
            r["inlineCode"],
            r["mathInline"],
            r["strikeWave"],
            r["fn"],
            r["mention"],
            r["hashtag"],
            r["emojiCode"],
            r["link"],
            r["url"],
            r["text"],
        ]
    )


def _quote(r: dict[str, P.Parser]) -> P.Parser:
    lines = P.seq(
        P.str_(">"),
        space.option(),
        P.seq(P.not_match(new_line), P.char).select(1).many(0).text(),
    ).select(2).sep(new_line, 1)
    parser = P.seq(new_line.option(), new_line.option(), P.line_begin, lines, new_line.option(), new_line.option()).select(3)

    def parse(input: str, index: int, state: P.State) -> P.Result:
        result = parser.handler(input, index, state)
        if not result.success:
            return result
        contents = result.value
        quote_index = result.index
        if len(contents) == 1 and len(contents[0]) == 0:
            return P.failure()
        content_parser = nest(r["fullParser"]).many(0)
        result = content_parser.handler("\n".join(contents), 0, state)
        if not result.success:
            return result
        return P.success(quote_index, M.QUOTE(merge_text(result.value)))

    return P.Parser(parse)


def _code_block(_r: dict[str, P.Parser]) -> P.Parser:
    mark = P.str_("```")
    return P.seq(
        new_line.option(),
        P.line_begin,
        mark,
        P.seq(P.not_match(new_line), P.char).select(1).many(0),
        new_line,
        P.seq(P.not_match(P.seq(new_line, mark, P.line_end)), P.char).select(1).many(1),
        new_line,
        mark,
        P.line_end,
        new_line.option(),
    ).map(lambda result: M.CODE_BLOCK("".join(result[5]), "".join(result[3]).strip() or None))


def _math_block(_r: dict[str, P.Parser]) -> P.Parser:
    open_ = P.str_("\\[")
    close = P.str_("\\]")
    return P.seq(
        new_line.option(),
        P.line_begin,
        open_,
        new_line.option(),
        P.seq(P.not_match(P.seq(new_line.option(), close)), P.char).select(1).many(1),
        new_line.option(),
        close,
        P.line_end,
        new_line.option(),
    ).map(lambda result: M.MATH_BLOCK("".join(result[4])))


def _center_tag(r: dict[str, P.Parser]) -> P.Parser:
    open_ = P.str_("<center>")
    close = P.str_("</center>")
    return P.seq(
        new_line.option(),
        P.line_begin,
        open_,
        new_line.option(),
        P.seq(P.not_match(P.seq(new_line.option(), close)), nest(r["inline"])).select(1).many(1),
        new_line.option(),
        close,
        P.line_end,
        new_line.option(),
    ).map(lambda result: M.CENTER(merge_text(result[4])))


def _bounded_inline(mark_text: str, child_parser: P.Parser, factory) -> P.Parser:
    mark = P.str_(mark_text)
    return seq_or_text(
        mark,
        P.seq(P.not_match(mark), child_parser).select(1).many(1),
        mark,
    ).map(lambda result: result if isinstance(result, str) else factory(merge_text(result[1])))


def _big(r: dict[str, P.Parser]) -> P.Parser:
    return _bounded_inline("***", nest(r["inline"]), lambda children: M.FN("tada", {}, children))


def _bold_asta(r: dict[str, P.Parser]) -> P.Parser:
    return _bounded_inline("**", nest(r["inline"]), M.BOLD)


def _tagged_inline(open_text: str, close_text: str, r: dict[str, P.Parser], factory) -> P.Parser:
    open_ = P.str_(open_text)
    close = P.str_(close_text)
    return seq_or_text(
        open_,
        P.seq(P.not_match(close), nest(r["inline"])).select(1).many(1),
        close,
    ).map(lambda result: result if isinstance(result, str) else factory(merge_text(result[1])))


def _bold_tag(r: dict[str, P.Parser]) -> P.Parser:
    return _tagged_inline("<b>", "</b>", r, M.BOLD)


def _bold_under(_r: dict[str, P.Parser]) -> P.Parser:
    mark = P.str_("__")
    return P.seq(mark, P.alt([alpha_and_num, space]).many(1), mark).map(lambda result: M.BOLD(merge_text(result[1])))


def _small_tag(r: dict[str, P.Parser]) -> P.Parser:
    return _tagged_inline("<small>", "</small>", r, M.SMALL)


def _italic_tag(r: dict[str, P.Parser]) -> P.Parser:
    return _tagged_inline("<i>", "</i>", r, M.ITALIC)


def _delimited_simple_italic(mark_text: str) -> P.Parser:
    mark = P.str_(mark_text)
    parser = P.seq(mark, P.alt([alpha_and_num, space]).many(1), mark)

    def parse(input: str, index: int, state: P.State) -> P.Result:
        result = parser.handler(input, index, state)
        if not result.success:
            return P.failure()
        if _ALNUM_AT_END.search(input[:index]):
            return P.failure()
        return P.success(result.index, M.ITALIC(merge_text(result.value[1])))

    return P.Parser(parse)


def _italic_asta(_r: dict[str, P.Parser]) -> P.Parser:
    return _delimited_simple_italic("*")


def _italic_under(_r: dict[str, P.Parser]) -> P.Parser:
    return _delimited_simple_italic("_")


def _strike_tag(r: dict[str, P.Parser]) -> P.Parser:
    return _tagged_inline("<s>", "</s>", r, M.STRIKE)


def _strike_wave(r: dict[str, P.Parser]) -> P.Parser:
    mark = P.str_("~~")
    return seq_or_text(
        mark,
        P.seq(P.not_match(P.alt([mark, new_line])), nest(r["inline"])).select(1).many(1),
        mark,
    ).map(lambda result: result if isinstance(result, str) else M.STRIKE(merge_text(result[1])))


def _unicode_emoji(_r: dict[str, P.Parser]) -> P.Parser:
    def parse(input: str, index: int, _state: P.State) -> P.Result:
        content = _emoji_at(input, index)
        if content is None:
            return P.failure()
        if content == "\ufe0f":
            return P.success(index + len(content), content)
        return P.success(index + len(content), M.UNI_EMOJI(content))

    return P.Parser(parse)


def _plain_tag(_r: dict[str, P.Parser]) -> P.Parser:
    open_ = P.str_("<plain>")
    close = P.str_("</plain>")
    return P.seq(
        open_,
        new_line.option(),
        P.seq(P.not_match(P.seq(new_line.option(), close)), P.char).select(1).many(1).text(),
        new_line.option(),
        close,
    ).select(2).map(M.PLAIN)


def _fn(r: dict[str, P.Parser]) -> P.Parser:
    fn_name = P.regexp(r"[a-z0-9_]+", re.I)
    arg = P.seq(
        P.regexp(r"[a-z0-9_]+", re.I),
        P.seq(P.str_("="), P.regexp(r"[a-z0-9_.-]+", re.I)).select(1).option(),
    ).map(lambda result: (result[0], result[1] if result[1] is not None else True))
    args = P.seq(P.str_("."), arg.sep(P.str_(","), 1)).select(1).map(lambda pairs: {k: v for k, v in pairs})
    fn_close = P.str_("]")
    return seq_or_text(
        P.str_("$["),
        fn_name,
        args.option(),
        P.str_(" "),
        P.seq(P.not_match(fn_close), nest(r["inline"])).select(1).many(1),
        fn_close,
    ).map(
        lambda result: result
        if isinstance(result, str)
        else M.FN(result[1], result[2] or {}, merge_text(result[4]))
    )


def _inline_code(_r: dict[str, P.Parser]) -> P.Parser:
    mark = P.str_("`")
    return P.seq(
        mark,
        P.seq(P.not_match(P.alt([mark, P.str_("´"), new_line])), P.char).select(1).many(1),
        mark,
    ).map(lambda result: M.INLINE_CODE("".join(result[1])))


def _math_inline(_r: dict[str, P.Parser]) -> P.Parser:
    open_ = P.str_("\\(")
    close = P.str_("\\)")
    return P.seq(
        open_,
        P.seq(P.not_match(P.alt([close, new_line])), P.char).select(1).many(1),
        close,
    ).map(lambda result: M.MATH_INLINE("".join(result[1])))


def _mention(_r: dict[str, P.Parser]) -> P.Parser:
    parser = P.seq(
        not_link_label,
        P.str_("@"),
        P.regexp(r"[a-z0-9_.-]+", re.I),
        P.seq(P.str_("@"), P.regexp(r"[a-z0-9_.-]+", re.I)).select(1).option(),
    )

    def parse(input: str, index: int, state: P.State) -> P.Result:
        result = parser.handler(input, index, state)
        if not result.success:
            return P.failure()
        if _ALNUM_AT_END.search(input[:index]):
            return P.failure()
        invalid = False
        result_index = result.index
        username = result.value[2]
        hostname = result.value[3]
        modified_host = hostname
        if hostname is not None:
            tail = re.search(r"[.-]+$", hostname)
            if tail is not None:
                modified_host = hostname[: -len(tail.group(0))]
                if len(modified_host) == 0:
                    invalid = True
                    modified_host = None
        modified_name = username
        tail = re.search(r"[.-]+$", username)
        if tail is not None:
            if modified_host is None:
                modified_name = username[: -len(tail.group(0))]
            else:
                invalid = True
        if len(modified_name) == 0 or re.match(r"[.-]", modified_name):
            invalid = True
        if modified_host is not None and re.match(r"[.-]", modified_host):
            invalid = True
        if invalid:
            return P.success(result_index, input[index:result_index])
        acct = f"@{modified_name}@{modified_host}" if modified_host is not None else f"@{modified_name}"
        return P.success(index + len(acct), M.MENTION(modified_name, modified_host, acct))

    return P.Parser(parse)


def _hashtag(_r: dict[str, P.Parser]) -> P.Parser:
    mark = P.str_("#")
    hashtag_char = P.seq(
        P.not_match(P.alt([P.regexp(r"[ \u3000\t.,!?'\"#:/\[\]【】()「」（）<>]"), space, new_line])),
        P.char,
    ).select(1)
    inner_item = P.lazy(
        lambda: P.alt(
            [
                P.seq(P.str_("("), nest(inner_item, hashtag_char).many(0), P.str_(")")),
                P.seq(P.str_("["), nest(inner_item, hashtag_char).many(0), P.str_("]")),
                P.seq(P.str_("「"), nest(inner_item, hashtag_char).many(0), P.str_("」")),
                P.seq(P.str_("（"), nest(inner_item, hashtag_char).many(0), P.str_("）")),
                hashtag_char,
            ]
        )
    )
    parser = P.seq(not_link_label, mark, inner_item.many(1).text()).select(2)

    def parse(input: str, index: int, state: P.State) -> P.Result:
        result = parser.handler(input, index, state)
        if not result.success:
            return P.failure()
        if _ALNUM_AT_END.search(input[:index]):
            return P.failure()
        if re.match(r"^[0-9]+$", result.value):
            return P.failure()
        return P.success(result.index, M.HASHTAG(result.value))

    return P.Parser(parse)


def _emoji_code(_r: dict[str, P.Parser]) -> P.Parser:
    side = P.not_match(P.regexp(r"[a-z0-9]", re.I))
    mark = P.str_(":")
    return P.seq(P.alt([P.line_begin, side]), mark, P.regexp(r"[a-z0-9_+-]+", re.I), mark, P.alt([P.line_end, side])).select(2).map(M.EMOJI_CODE)


def _link(r: dict[str, P.Parser]) -> P.Parser:
    def label_parse(input: str, index: int, state: P.State) -> P.Result:
        prev = state.get("linkLabel")
        state["linkLabel"] = True
        try:
            return r["inline"].handler(input, index, state)
        finally:
            state["linkLabel"] = prev

    label_inline = P.Parser(label_parse)
    close_label = P.str_("]")
    parser = P.seq(
        not_link_label,
        P.alt([P.str_("?["), P.str_("[")]),
        P.seq(P.not_match(P.alt([close_label, new_line])), nest(label_inline)).select(1).many(1),
        close_label,
        P.str_("("),
        P.alt([r["urlAlt"], r["url"]]),
        P.str_(")"),
    )

    def parse(input: str, index: int, state: P.State) -> P.Result:
        result = parser.handler(input, index, state)
        if not result.success:
            return P.failure()
        prefix = result.value[1]
        label = result.value[2]
        url = result.value[5]
        if isinstance(url, str):
            return P.failure()
        return P.success(result.index, M.LINK(prefix == "?[", url["props"]["url"], merge_text(label)))

    return P.Parser(parse)


def _url(_r: dict[str, P.Parser]) -> P.Parser:
    url_char = P.regexp(r"[.,a-z0-9_/:%#@$&?!~=+-]", re.I)
    inner_item = P.lazy(
        lambda: P.alt(
            [
                P.seq(P.str_("("), nest(inner_item, url_char).many(0), P.str_(")")),
                P.seq(P.str_("["), nest(inner_item, url_char).many(0), P.str_("]")),
                url_char,
            ]
        )
    )
    parser = P.seq(not_link_label, P.regexp(r"https?://"), inner_item.many(1).text())

    def parse(input: str, index: int, state: P.State) -> P.Result:
        result = parser.handler(input, index, state)
        if not result.success:
            return P.failure()
        result_index = result.index
        modified_index = result_index
        schema = result.value[1]
        content = result.value[2]
        tail = re.search(r"[.,]+$", content)
        if tail is not None:
            modified_index -= len(tail.group(0))
            content = content[: -len(tail.group(0))]
            if len(content) == 0:
                return P.success(result_index, input[index:result_index])
        return P.success(modified_index, M.N_URL(schema + content, False))

    return P.Parser(parse)


def _url_alt(_r: dict[str, P.Parser]) -> P.Parser:
    open_ = P.str_("<")
    close = P.str_(">")
    parser = P.seq(
        not_link_label,
        open_,
        P.regexp(r"https?://"),
        P.seq(P.not_match(P.alt([close, space])), P.char).select(1).many(1),
        close,
    ).text()

    def parse(input: str, index: int, state: P.State) -> P.Result:
        result = parser.handler(input, index, state)
        if not result.success:
            return P.failure()
        return P.success(result.index, M.N_URL(result.value[1:-1], True))

    return P.Parser(parse)


def _search(_r: dict[str, P.Parser]) -> P.Parser:
    button = P.alt([P.regexp(r"\[(検索|search)\]", re.I), P.regexp(r"(検索|search)", re.I)])
    return P.seq(
        new_line.option(),
        P.line_begin,
        P.seq(P.not_match(P.alt([new_line, P.seq(space, button, P.line_end)])), P.char).select(1).many(1),
        space,
        button,
        P.line_end,
        new_line.option(),
    ).map(lambda result: M.SEARCH("".join(result[2]), f"{''.join(result[2])}{result[3]}{result[4]}"))


language = P.create_language(
    {
        "fullParser": _full_parser,
        "simpleParser": _simple_parser,
        "full": _full,
        "simple": _simple,
        "inline": _inline,
        "quote": _quote,
        "codeBlock": _code_block,
        "mathBlock": _math_block,
        "centerTag": _center_tag,
        "big": _big,
        "boldAsta": _bold_asta,
        "boldTag": _bold_tag,
        "boldUnder": _bold_under,
        "smallTag": _small_tag,
        "italicTag": _italic_tag,
        "italicAsta": _italic_asta,
        "italicUnder": _italic_under,
        "strikeTag": _strike_tag,
        "strikeWave": _strike_wave,
        "unicodeEmoji": _unicode_emoji,
        "plainTag": _plain_tag,
        "fn": _fn,
        "inlineCode": _inline_code,
        "mathInline": _math_inline,
        "mention": _mention,
        "hashtag": _hashtag,
        "emojiCode": _emoji_code,
        "link": _link,
        "url": _url,
        "urlAlt": _url_alt,
        "search": _search,
        "text": lambda _r: P.char,
    }
)


def full_parser(input: str, nest_limit: int | None = None) -> list[M.MfmNode]:
    result = language["fullParser"].handler(
        input,
        0,
        {"nestLimit": 20 if nest_limit is None else nest_limit, "depth": 0, "linkLabel": False, "trace": False},
    )
    if not result.success:
        raise ValueError("Unexpected parse error")
    return merge_text(result.value)


def simple_parser(input: str) -> list[M.MfmNode]:
    result = language["simpleParser"].handler(input, 0, {"nestLimit": float("inf"), "depth": 0, "linkLabel": False})
    if not result.success:
        raise ValueError("Unexpected parse error")
    return merge_text(result.value)

