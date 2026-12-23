import pytest

from megaforth.vm import ForthError, ForthInterpreter


class TestComparisons:
    def test_equal(self) -> None:
        forth = ForthInterpreter()
        forth.eval("3 3 = 3 4 =")
        assert forth.stack == [-1, 0]

    def test_less_than(self) -> None:
        forth = ForthInterpreter()
        forth.eval("2 5 < 5 2 < 3 3 <")
        assert forth.stack == [-1, 0, 0]

    def test_greater_than(self) -> None:
        forth = ForthInterpreter()
        forth.eval("5 2 > 2 5 > 3 3 >")
        assert forth.stack == [-1, 0, 0]

    def test_zero_equal(self) -> None:
        forth = ForthInterpreter()
        forth.eval("0 0= 1 0= -1 0=")
        assert forth.stack == [-1, 0, 0]


class TestIfThen:
    def test_if_then_executes_body_when_true(self) -> None:
        forth = ForthInterpreter()
        forth.eval(": ABS ( n -- |n| ) DUP 0 < IF 0 SWAP - THEN ;")
        forth.eval("-5 ABS")
        assert forth.stack == [5]

    def test_if_then_skips_body_when_false(self) -> None:
        forth = ForthInterpreter()
        forth.eval(": ABS ( n -- |n| ) DUP 0 < IF 0 SWAP - THEN ;")
        forth.eval("5 ABS")
        assert forth.stack == [5]

    def test_if_treats_any_nonzero_as_true(self) -> None:
        forth = ForthInterpreter()
        forth.eval(": CHECK IF 100 THEN 1 ;")
        forth.eval("42 CHECK")
        assert forth.stack == [100, 1]

    def test_if_then_continues_after_then_when_false(self) -> None:
        forth = ForthInterpreter()
        forth.eval(": CHECK IF 100 THEN 1 ;")
        forth.eval("0 CHECK")
        assert forth.stack == [1]


class TestIfElseThen:
    def test_if_else_then_branches_correctly(self) -> None:
        forth = ForthInterpreter()
        forth.eval(": SIGN ( n -- -1|1 ) 0 < IF -1 ELSE 1 THEN ;")
        forth.eval("-3 SIGN 3 SIGN 0 SIGN")
        assert forth.stack == [-1, 1, 1]

    def test_nested_if_else_then(self) -> None:
        forth = ForthInterpreter()
        forth.eval(
            ": CLASSIFY ( n -- -1|0|1 ) "
            "DUP 0 < IF DROP -1 "
            "ELSE 0 = IF 0 ELSE 1 THEN "
            "THEN ;"
        )
        forth.eval("-10 CLASSIFY 0 CLASSIFY 10 CLASSIFY")
        assert forth.stack == [-1, 0, 1]


class TestLoops:
    def test_begin_until_counts_down(self) -> None:
        forth = ForthInterpreter()
        forth.eval(": COUNTDOWN ( n -- ... 0 ) BEGIN DUP 1 - DUP 0 = UNTIL ;")
        forth.eval("3 COUNTDOWN")
        assert forth.stack == [3, 2, 1, 0]

    def test_begin_while_repeat_sums_down_to_zero(self) -> None:
        forth = ForthInterpreter()
        forth.eval(
            ": SUM-TO ( n -- sum ) "
            "0 SWAP BEGIN DUP 0 > WHILE DUP ROT + SWAP 1 - REPEAT DROP ;"
        )
        forth.eval("5 SUM-TO")
        assert forth.stack == [15]

    def test_begin_while_repeat_skips_when_initially_false(self) -> None:
        forth = ForthInterpreter()
        forth.eval(
            ": SUM-TO ( n -- sum ) "
            "0 SWAP BEGIN DUP 0 > WHILE DUP ROT + SWAP 1 - REPEAT DROP ;"
        )
        forth.eval("0 SUM-TO")
        assert forth.stack == [0]


class TestControlFlowErrors:
    def test_then_without_if_raises_error(self) -> None:
        forth = ForthInterpreter()
        with pytest.raises(ForthError):
            forth.eval(": BAD THEN ;")

    def test_else_without_if_raises_error(self) -> None:
        forth = ForthInterpreter()
        with pytest.raises(ForthError):
            forth.eval(": BAD ELSE ;")

    def test_unclosed_if_raises_error_at_semicolon(self) -> None:
        forth = ForthInterpreter()
        with pytest.raises(ForthError):
            forth.eval(": BAD IF 1 ;")
