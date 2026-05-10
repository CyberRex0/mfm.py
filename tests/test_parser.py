import mfmpy as mfm


def test_parse_simple_text_and_emoji():
    assert mfm.parse_simple("abc") == [mfm.TEXT("abc")]
    assert mfm.parse_simple("abc#abc") == [mfm.TEXT("abc#abc")]
    assert mfm.parse_simple("abc#️⃣abc") == [mfm.TEXT("abc"), mfm.UNI_EMOJI("#️⃣"), mfm.TEXT("abc")]
    assert mfm.parse_simple("\ufe0f") == [mfm.TEXT("\ufe0f")]


def test_parse_simple_emoji_code_boundaries():
    assert mfm.parse_simple(":foo:") == [mfm.EMOJI_CODE("foo")]
    assert mfm.parse_simple("foo:bar:baz") == [mfm.TEXT("foo:bar:baz")]
    assert mfm.parse_simple("12:34:56") == [mfm.TEXT("12:34:56")]
    assert mfm.parse_simple("あ:bar:い") == [mfm.TEXT("あ"), mfm.EMOJI_CODE("bar"), mfm.TEXT("い")]
    assert mfm.parse_simple("foo **bar** baz") == [mfm.TEXT("foo **bar** baz")]


def test_quote_blocks():
    assert mfm.parse("> abc") == [mfm.QUOTE([mfm.TEXT("abc")])]
    assert mfm.parse("\n> abc\n> 123\n") == [mfm.QUOTE([mfm.TEXT("abc\n123")])]
    assert mfm.parse("> ") == [mfm.TEXT("> ")]
    assert mfm.parse("\n> foo\n> bar\n\nhoge") == [mfm.QUOTE([mfm.TEXT("foo\nbar")]), mfm.TEXT("hoge")]
    assert mfm.parse("\n> foo\n\n> bar\n\nhoge") == [
        mfm.QUOTE([mfm.TEXT("foo")]),
        mfm.QUOTE([mfm.TEXT("bar")]),
        mfm.TEXT("hoge"),
    ]


def test_block_syntaxes():
    assert mfm.parse("MFM 書き方 123 Search") == [mfm.SEARCH("MFM 書き方 123", "MFM 書き方 123 Search")]
    assert mfm.parse("abc\nhoge piyo bebeyo 検索\n123") == [
        mfm.TEXT("abc"),
        mfm.SEARCH("hoge piyo bebeyo", "hoge piyo bebeyo 検索"),
        mfm.TEXT("123"),
    ]
    assert mfm.parse("```js\nconst a = 1;\n```") == [mfm.CODE_BLOCK("const a = 1;", "js")]
    assert mfm.parse("```\naaa```bbb\n```") == [mfm.CODE_BLOCK("aaa```bbb", None)]
    assert mfm.parse("\\[math1\\]") == [mfm.MATH_BLOCK("math1")]
    assert mfm.parse("before\\[aaa\\]") == [mfm.TEXT("before\\[aaa\\]")]
    assert mfm.parse("<center>abc</center>") == [mfm.CENTER([mfm.TEXT("abc")])]


def test_inline_styles_and_code():
    assert mfm.parse("***123**abc**123***") == [
        mfm.FN("tada", {}, [mfm.TEXT("123"), mfm.BOLD([mfm.TEXT("abc")]), mfm.TEXT("123")])
    ]
    assert mfm.parse("<b>123~~abc~~123</b>") == [
        mfm.BOLD([mfm.TEXT("123"), mfm.STRIKE([mfm.TEXT("abc")]), mfm.TEXT("123")])
    ]
    assert mfm.parse("<small>abc**123**abc</small>") == [
        mfm.SMALL([mfm.TEXT("abc"), mfm.BOLD([mfm.TEXT("123")]), mfm.TEXT("abc")])
    ]
    assert mfm.parse("before*abc*after") == [mfm.TEXT("before*abc*after")]
    assert mfm.parse("あいう*abc*えお") == [mfm.TEXT("あいう"), mfm.ITALIC([mfm.TEXT("abc")]), mfm.TEXT("えお")]
    assert mfm.parse("`foo\nbar`") == [mfm.TEXT("`foo\nbar`")]
    assert mfm.parse("`foo´bar`") == [mfm.TEXT("`foo´bar`")]
    assert mfm.parse("\\(x = 1\\)") == [mfm.MATH_INLINE("x = 1")]


def test_mention_boundaries():
    assert mfm.parse("@abc") == [mfm.MENTION("abc", None, "@abc")]
    assert mfm.parse("abc@example.com") == [mfm.TEXT("abc@example.com")]
    assert mfm.parse("@bsky.brid.gy@bsky.brid.gy") == [
        mfm.MENTION("bsky.brid.gy", "bsky.brid.gy", "@bsky.brid.gy@bsky.brid.gy")
    ]
    assert mfm.parse("@-abc") == [mfm.TEXT("@-abc")]
    assert mfm.parse("@abc-") == [mfm.MENTION("abc", None, "@abc"), mfm.TEXT("-")]
    assert mfm.parse("@abc@aaa.") == [mfm.MENTION("abc", "aaa", "@abc@aaa"), mfm.TEXT(".")]
    assert mfm.parse("@abc@-aaa") == [mfm.TEXT("@abc@-aaa")]


def test_hashtag_url_link_and_fn():
    assert mfm.parse("abc#abc") == [mfm.TEXT("abc#abc")]
    assert mfm.parse("あいう#abc") == [mfm.TEXT("あいう"), mfm.HASHTAG("abc")]
    assert mfm.parse("#123") == [mfm.TEXT("#123")]
    assert mfm.parse("「#foo(bar)」") == [mfm.TEXT("「"), mfm.HASHTAG("foo(bar)"), mfm.TEXT("」")]
    assert mfm.parse("https://misskey.io/@ai.") == [mfm.N_URL("https://misskey.io/@ai"), mfm.TEXT(".")]
    assert mfm.parse("https://.") == [mfm.TEXT("https://.")]
    assert mfm.parse("<https://example.com/あ>") == [mfm.N_URL("https://example.com/あ", True)]
    assert mfm.parse("[Ai](https://github.com/syuilo/ai)") == [
        mfm.LINK(False, "https://github.com/syuilo/ai", [mfm.TEXT("Ai")])
    ]
    assert mfm.parse("?[Ai](https://github.com/syuilo/ai)") == [
        mfm.LINK(True, "https://github.com/syuilo/ai", [mfm.TEXT("Ai")])
    ]
    assert mfm.parse("$[spin.speed=1s,alternate Hello]") == [
        mfm.FN("spin", {"speed": "1s", "alternate": True}, [mfm.TEXT("Hello")])
    ]


def test_plain_and_unicode_emoji():
    assert mfm.parse("今起きた😇") == [mfm.TEXT("今起きた"), mfm.UNI_EMOJI("😇")]
    assert mfm.parse("abc#️⃣123") == [mfm.TEXT("abc"), mfm.UNI_EMOJI("#️⃣"), mfm.TEXT("123")]
    assert mfm.parse("<plain>Hello</plain>") == [mfm.PLAIN("Hello")]

