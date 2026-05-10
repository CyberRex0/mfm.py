import mfmpy as mfm


def test_to_string_round_trips_core_examples():
    input_text = """before
<center>
Hello $[tada everynyan! 🎉]

I'm @ai, A bot of misskey!

https://github.com/syuilo/ai
</center>
after"""
    assert mfm.to_string(mfm.parse(input_text)) == input_text
    assert mfm.to_string(mfm.parse("$[tada Hello]")[0]) == "$[tada Hello]"
    assert mfm.to_string(mfm.parse("\n> abc\n> \n> 123\n")) == "> abc\n> \n> 123"
    assert mfm.to_string(mfm.parse("***abc***")) == "$[tada abc]"
    assert mfm.to_string(mfm.parse("a\n<plain>Hello</plain>\nb")) == "a\n<plain>\nHello\n</plain>\nb"


def test_aliases():
    assert mfm.parseSimple(":foo:") == [mfm.EMOJI_CODE("foo")]
    assert mfm.toString(mfm.parse("**abc**")) == "**abc**"


def test_inspect_and_extract():
    result = mfm.parse("good morning $[tada everyone!]")
    mfm.inspect(result, lambda node: node["props"].__setitem__("text", node["props"]["text"].replace("one", "nyan")) if node["type"] == "text" else None)
    assert mfm.to_string(result) == "good morning $[tada everynyan!]"

    nodes = mfm.parse("abc:hoge:$[tada 123 @hoge :foo:]:piyo:")
    assert mfm.extract(nodes, lambda node: node["type"] == "emojiCode") == [
        mfm.EMOJI_CODE("hoge"),
        mfm.EMOJI_CODE("foo"),
        mfm.EMOJI_CODE("piyo"),
    ]
