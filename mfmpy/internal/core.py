from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable


@dataclass(slots=True)
class Result:
    success: bool
    index: int = 0
    value: Any = None


State = dict[str, Any]
Handler = Callable[[str, int, State], Result]


def success(index: int, value: Any) -> Result:
    return Result(True, index, value)


def failure() -> Result:
    return Result(False)


class Parser:
    def __init__(self, handler: Handler, name: str | None = None):
        self._handler = handler
        self.name = name

    def handler(self, input: str, index: int, state: State) -> Result:
        return self._handler(input, index, state)

    def map(self, fn: Callable[[Any], Any]) -> Parser:
        def parse(input: str, index: int, state: State) -> Result:
            result = self.handler(input, index, state)
            if not result.success:
                return result
            return success(result.index, fn(result.value))

        return Parser(parse)

    def text(self) -> Parser:
        def parse(input: str, index: int, state: State) -> Result:
            result = self.handler(input, index, state)
            if not result.success:
                return result
            return success(result.index, input[index : result.index])

        return Parser(parse)

    def many(self, min_count: int) -> Parser:
        def parse(input: str, index: int, state: State) -> Result:
            latest_index = index
            accum: list[Any] = []
            while latest_index < len(input):
                result = self.handler(input, latest_index, state)
                if not result.success:
                    break
                if result.index == latest_index:
                    break
                latest_index = result.index
                accum.append(result.value)
            if len(accum) < min_count:
                return failure()
            return success(latest_index, accum)

        return Parser(parse)

    def sep(self, separator: Parser, min_count: int) -> Parser:
        if min_count < 1:
            raise ValueError('"min" must be greater than or equal to 1.')
        return seq(self, seq(separator, self).select(1).many(min_count - 1)).map(
            lambda result: [result[0], *result[1]]
        )

    def select(self, key: int) -> Parser:
        return self.map(lambda value: value[key])

    def option(self) -> Parser:
        return alt([self, succeeded(None)])


def str_(value: str) -> Parser:
    def parse(input: str, index: int, _state: State) -> Result:
        if input.startswith(value, index):
            return success(index + len(value), value)
        return failure()

    return Parser(parse)


def regexp(pattern: str | re.Pattern[str], flags: int = 0) -> Parser:
    compiled = re.compile(pattern, flags) if isinstance(pattern, str) else pattern

    def parse(input: str, index: int, _state: State) -> Result:
        result = compiled.match(input, index)
        if result is None:
            return failure()
        return success(result.end(), result.group(0))

    return Parser(parse)


def seq(*parsers: Parser) -> Parser:
    def parse(input: str, index: int, state: State) -> Result:
        latest_index = index
        accum: list[Any] = []
        for parser in parsers:
            result = parser.handler(input, latest_index, state)
            if not result.success:
                return result
            latest_index = result.index
            accum.append(result.value)
        return success(latest_index, accum)

    return Parser(parse)


def alt(parsers: list[Parser]) -> Parser:
    def parse(input: str, index: int, state: State) -> Result:
        for parser in parsers:
            result = parser.handler(input, index, state)
            if result.success:
                return result
        return failure()

    return Parser(parse)


def succeeded(value: Any) -> Parser:
    return Parser(lambda _input, index, _state: success(index, value))


def not_match(parser: Parser) -> Parser:
    def parse(input: str, index: int, state: State) -> Result:
        result = parser.handler(input, index, state)
        return success(index, None) if not result.success else failure()

    return Parser(parse)


cr = str_("\r")
lf = str_("\n")
crlf = str_("\r\n")
newline = alt([crlf, cr, lf])


def _char(input: str, index: int, _state: State) -> Result:
    if index >= len(input):
        return failure()
    return success(index + 1, input[index])


char = Parser(_char)


def _line_begin(input: str, index: int, _state: State) -> Result:
    if index == 0 or input[index - 1] in "\r\n":
        return success(index, None)
    return failure()


def _line_end(input: str, index: int, _state: State) -> Result:
    if index == len(input) or input[index : index + 1] in ("\r", "\n"):
        return success(index, None)
    return failure()


line_begin = Parser(_line_begin)
line_end = Parser(_line_end)


def lazy(fn: Callable[[], Parser]) -> Parser:
    parser: Parser | None = None

    def parse(input: str, index: int, state: State) -> Result:
        nonlocal parser
        if parser is None:
            parser = fn()
        return parser.handler(input, index, state)

    return Parser(parse)


def create_language(syntaxes: dict[str, Callable[[dict[str, Parser]], Parser]]) -> dict[str, Parser]:
    rules: dict[str, Parser] = {}
    for key in syntaxes:
        rules[key] = lazy(lambda key=key: _named_parser(key, syntaxes[key](rules)))
    return rules


def _named_parser(name: str, parser: Parser) -> Parser:
    parser.name = name
    return parser

