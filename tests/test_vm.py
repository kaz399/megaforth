from megaforth.vm import ForthInterpreter


def test_single_line_comment_ignores_content_and_executes_following_tokens() -> None:
    forth = ForthInterpreter()

    forth.eval("( push two numbers ) 2 3 +")

    assert forth.stack == [5]
    assert forth.commenting is False


def test_multiline_comment_spans_multiple_eval_calls() -> None:
    forth = ForthInterpreter()

    forth.eval("10 ( start of comment")
    assert forth.commenting is True
    assert forth.stack == [10]

    forth.eval("ignored tokens + - * / unknown_word")
    assert forth.commenting is True
    assert forth.stack == [10]

    forth.eval("end of comment ) 5 +")
    assert forth.commenting is False
    assert forth.stack == [15]


def test_comment_inside_word_definition() -> None:
    forth = ForthInterpreter()

    forth.eval(": DOUBLE ( n -- 2n")
    forth.eval("  doubles the top of stack ) DUP + ;")
    forth.eval("7 DOUBLE")

    assert forth.compiling is False
    assert forth.commenting is False
    assert forth.stack == [14]


def test_unclosed_comment_leaves_commenting_true() -> None:
    forth = ForthInterpreter()

    forth.eval("( unclosed comment")

    assert forth.commenting is True
    assert forth.stack == []
