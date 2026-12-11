#
# vm.py
#
# Copyright 2026 Yabe Kazuhiro
#

import copy
from collections.abc import Callable
from logging import getLogger
from typing import Self

logger = getLogger(__name__)


class Word:
    def __init__(
        self,
        action: Callable[[], object] | list[str | int | Self],
        immediate: bool = False,
    ):
        self.action: Callable[[], object] | list[str | int | Self] = action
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
        self.current_word_body: list[str | int | Word] = []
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
        self._add_builtin("RECURSE", self._recurse, immediate=True)
        self._add_builtin(
            "HERE", lambda: self.stack.append(len(self.current_word_body))
        )
        self._add_builtin(",", lambda: self.current_word_body.append(self.pop()))
        self._add_builtin("PATCH!", self._patch)
        self._add_builtin("COMPILE", self._compile)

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

    def _recurse(self) -> None:
        if self.current_word_name is not None:
            self.current_word_body.append(self.current_word_name)
        else:
            raise RuntimeError("RECURSE must be used in word definition")

    def _patch(self) -> None:
        addr = self.pop()
        val = self.pop()
        self.current_word_body[addr] = val

    def _compile(self) -> None:
        tok = self.next_token()
        if tok is None:
            raise RuntimeError("Expected token after 'COMPILE'")
        self.current_word_body.append(tok)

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
        if isinstance(word.action, Word):
            logger.debug("word -> Word")
            self.execute_word(word.action)
        elif callable(word.action):
            logger.debug("word -> Callable")
            word.action()
        elif isinstance(word.action, list):
            logger.debug("word -> sub token")

            ip: int = 0
            while ip < len(word.action):
                inst = word.action[ip]
                ip += 1
                if inst == "0BRANCH":
                    target = word.action[ip]
                    ip += 1
                    if self.pop() == 0:
                        assert isinstance(target, int)
                        logger.debug("0BRANCH [TRUE] branch to %d", target)
                        ip = target
                    logger.debug("0BRANCH [FALSE]")
                elif inst == "BRANCH":
                    target = word.action[ip]
                    assert isinstance(target, int)
                    ip = target
                    logger.debug("branch to %d", target)
                else:
                    assert isinstance(inst, (str, Word))
                    self._exec_token(inst)

    def _exec_token(self, token: str | Word) -> None:
        logger.debug("exec token")
        if isinstance(token, Word):
            logger.debug("token -> Word")
            self.execute_word(token)
        else:
            upper = token.upper()
            if upper in self.dictionary:
                logger.debug("token -> Word in dict")
                self.execute_word(self.dictionary[upper])
            else:
                try:
                    logger.debug("token -> try to push as number value")
                    self.push(int(token))
                    logger.debug("success")
                except ValueError:
                    logger.debug("failed")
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
                if upper in self.dictionary:
                    word = self.dictionary[upper]
                    if word.immediate:
                        self.execute_word(self.dictionary[upper])
                    else:
                        binded_word = copy.deepcopy(word)
                        self.current_word_body.append(binded_word)
                else:
                    self.current_word_body.append(token)
            else:
                self._exec_token(token)
