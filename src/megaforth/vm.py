#
# vm.py
#
# Copyright 2026 Yabe Kazuhiro
#

from collections.abc import Callable
from logging import getLogger

logger = getLogger(__name__)


class Word:
    def __init__(
        self, action: Callable[[], object] | list[str], immediate: bool = False
    ):
        self.action = action
        self.immediate = immediate


class ForthInterpreter:
    """experimental forth interpreter"""

    FORTH_TRUE = -1
    FORTH_FALSE = 0

    def __init__(self) -> None:
        self.stack: list[int] = []
        self.dictionary: dict[str | None, Word] = {}
        self.compiling: bool = False
        self.commenting: bool = False
        self.current_word_name: str | None = None
        self.current_word_body: list[str] = []
        self.last_word: Word | None = None

        self.tokens: list[str] = []
        self.pos: int = 0

        self._init_builtins()

    def _add_builtin(
        self, name: str, action: Callable, immediate: bool = False
    ) -> None:
        logger.debug("%s (immediate=%s) %s", name, immediate, str(action))
        self.dictionary[name] = Word(action, immediate)

    def _init_builtins(self) -> None:
        self._add_builtin("+", lambda: self._binop(lambda a, b: a + b))
        self._add_builtin("-", lambda: self._binop(lambda a, b: a - b))
        self._add_builtin("*", lambda: self._binop(lambda a, b: a * b))
        self._add_builtin("/", lambda: self._binop(lambda a, b: a // b))
        self._add_builtin("AND", lambda: self._binop(lambda a, b: a & b))
        self._add_builtin("OR", lambda: self._binop(lambda a, b: a | b))
        self._add_builtin("INVERT", lambda: self._invert)

        self._add_builtin("=", lambda: self._compareop(lambda a, b: a == b))
        self._add_builtin("<", lambda: self._compareop(lambda a, b: a < b))
        self._add_builtin(">", lambda: self._compareop(lambda a, b: a > b))
        self._add_builtin("0=", self._iszero)

        self._add_builtin("DUP", self._dup)
        self._add_builtin("DROP", self.pop)
        self._add_builtin("SWAP", self._swap)
        self._add_builtin("OVER", self._over)
        self._add_builtin("ROT", self._rot)
        self._add_builtin(".", lambda: print(self.pop(), end=" "))
        self._add_builtin(
            ".S", lambda: print(f"<{len(self.stack)}> {self.stack}", end=" ")
        )

        self._add_builtin(":", self._colon)
        self._add_builtin(";", self._semicolon, immediate=True)
        self._add_builtin("IMMEDIATE", self._make_immediate)

        self._add_builtin("[", self._lbracket, immediate=True)
        self._add_builtin("]", self._rbracket)
        self._add_builtin("LITERAL", self._literal, immediate=True)

        self._add_builtin("(", self._comment, immediate=True)

    def push(self, value: int) -> None:
        self.stack.append(value)
        logger.debug("push: %s", str(value))
        logger.debug("(compiling:%s) %s", self.compiling, self.stack)

    def pop(self) -> int:
        if not self.stack:
            raise RuntimeError("Stack underflow")
        value: int = self.stack.pop()
        logger.debug("pop:  %s", str(value))
        logger.debug("(compiling:%s) %s", self.compiling, self.stack)
        return value

    def next_token(self) -> str | None:
        if self.pos >= len(self.tokens):
            return None
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def _binop(self, op: Callable) -> None:
        b, a = self.pop(), self.pop()
        self.push(op(a, b))

    def _compareop(self, op: Callable) -> None:
        b, a = self.pop(), self.pop()
        if op(a, b):
            self.push(self.FORTH_TRUE)
        else:
            self.push(self.FORTH_FALSE)

    def _iszero(self) -> None:
        a = self.pop()
        if a == 0:
            self.push(self.FORTH_TRUE)
        else:
            self.push(self.FORTH_FALSE)

    def _invert(self) -> None:
        self.push(~self.pop())

    def _dup(self) -> None:
        a = self.pop()
        self.push(a)
        self.push(a)

    def _swap(self) -> None:
        b, a = self.pop(), self.pop()
        self.push(b)
        self.push(a)

    def _over(self) -> None:
        b, a = self.pop(), self.pop()
        self.push(a)
        self.push(b)
        self.push(a)

    def _rot(self) -> None:
        c, b, a = self.pop(), self.pop(), self.pop()
        self.push(b)
        self.push(c)
        self.push(a)

    def _colon(self) -> None:
        name = self.next_token()
        if not name:
            raise RuntimeError("Expected word name after ':'")
        self.compiling = True
        self.current_word_name = name.upper()
        self.current_word_body = []

    def _semicolon(self) -> None:
        word = Word(self.current_word_body, immediate=False)
        self.dictionary[self.current_word_name] = word
        self.last_word = word
        self.compiling = False
        self.current_word_name = None
        self.current_word_body = []

    def _make_immediate(self) -> None:
        if not self.last_word:
            raise RuntimeError("No word defined yet")
        self.last_word.immediate = True

    def _lbracket(self) -> None:
        self.compiling = False

    def _rbracket(self) -> None:
        self.compiling = True

    def _literal(self) -> None:
        val = self.pop()
        self.current_word_body.append(str(val))

    def _comment(self) -> None:
        self.commenting = True

    def execute_word(self, word: Word) -> None:
        if callable(word.action):
            word.action()
        else:
            for sub_token in word.action:
                self._exec_token(sub_token)

    def _exec_token(self, token: str) -> None:
        upper = token.upper()
        if upper in self.dictionary:
            self.execute_word(self.dictionary[upper])
        else:
            try:
                self.push(int(token))
            except ValueError:
                raise RuntimeError(f"Unknown word: {token}")

    def eval(self, code: str) -> None:
        self.tokens = code.split()
        self.pos = 0
        while True:
            token = self.next_token()
            if token is None:
                break
            if self.commenting:
                if token == ")":
                    self.commenting = False
                continue

            upper = token.upper()

            if self.compiling:
                if upper in self.dictionary and self.dictionary[upper].immediate:
                    self.execute_word(self.dictionary[upper])
                else:
                    self.current_word_body.append(token)
            else:
                self._exec_token(token)

