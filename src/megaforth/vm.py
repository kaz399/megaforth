# i
# vm.py
#
# Copyright 2026 Yabe Kazuhiro
#

import operator
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from logging import getLogger

logger = getLogger(__name__)

type Primitive = Callable[[], object]
type Instruction = str | int | Word
type WordAction = Primitive | list[Instruction]


@dataclass(eq=False)
class Word:
    action: WordAction
    immediate: bool = False


class ForthInterpreter:
    """experimental forth interpreter"""

    FORTH_TRUE = -1
    FORTH_FALSE = 0

    PREDEFINED = """
    : IF 0BRANCH HERE 0 , ; IMMEDIATE
    : THEN HERE SWAP PATCH! ; IMMEDIATE
    : ELSE BRANCH HERE 0 , SWAP HERE SWAP PATCH! ; IMMEDIATE
    : BEGIN HERE ; IMMEDIATE
    : UNTIL 0BRANCH , ; IMMEDIATE
    : WHILE 0BRANCH HERE 0 , ; IMMEDIATE
    : REPEAT SWAP BRANCH , HERE SWAP PATCH! ; IMMEDIATE
    """

    def __init__(self) -> None:
        self.stack: list[int] = []
        self.loop_stack: list[int] = []
        self.memory: list[int] = []
        self.dictionary: dict[str | None, Word] = {}
        self.compiling: bool = False
        self.commenting: bool = False
        self.current_word_name: str | None = None
        self.current_word_body: list[Instruction] = []
        self.last_word: Word | None = None
        self.stack_depth_at_word_definition = 0

        self.tokens: list[str] = []
        self.pos: int = 0

        self._init_builtins()
        self.eval(self.PREDEFINED)

    def _init_builtins(self) -> None:
        self._init_arithmetic()
        self._init_comparison()
        self._init_stack()
        self._init_memory()
        self._init_compiler()
        self._init_io()
        self._init_parser()

    def _init_arithmetic(self) -> None:
        self._add_builtin("INVERT", self._invert)
        operators = {
            "+": operator.add,
            "-": operator.sub,
            "*": operator.mul,
            "/": operator.floordiv,
            "AND": operator.and_,
            "OR": operator.or_,
            "LSHIFT": operator.lshift,
            "RSHIFT": operator.rshift,
        }
        for name, op in operators.items():
            self._add_builtin(name, partial(self._binop, op))

    def _init_comparison(self) -> None:
        self._add_builtin("0=", self._iszero)
        operators = {
            "=": operator.eq,
            "<": operator.lt,
            ">": operator.gt,
        }
        for name, op in operators.items():
            self._add_builtin(name, partial(self._compareop, op))

    def _init_stack(self) -> None:
        self._add_builtin("DUP", self._dup)
        self._add_builtin("DROP", self.pop)
        self._add_builtin("SWAP", self._swap)
        self._add_builtin("OVER", self._over)
        self._add_builtin("ROT", self._rot)

    def _init_memory(self) -> None:
        self._add_builtin("VARIABLE", self._variable)
        self._add_builtin("@", self._fetch)
        self._add_builtin("!", self._store)

    def _init_compiler(self) -> None:
        self._add_builtin(":", self._colon)
        self._add_builtin(";", self._semicolon, immediate=True)
        self._add_builtin("IMMEDIATE", self._make_immediate)
        self._add_builtin("RECURSE", self._recurse, immediate=True)
        self._add_builtin("HERE", self._here)
        self._add_builtin(",", self._comma)
        self._add_builtin("PATCH!", self._patch)
        self._add_builtin("BRANCH", partial(self._emit, "BRANCH"))
        self._add_builtin("0BRANCH", partial(self._emit, "0BRANCH"))
        self._add_builtin("POSTPONE", self._postpone, immediate=True)
        self._add_builtin("LITERAL", self._literal, immediate=True)

    def _init_io(self) -> None:
        self._add_builtin(".", self._dot)
        self._add_builtin(".S", self._dot_s)
        self._add_builtin("CR", print)

    def _init_parser(self) -> None:
        self._add_builtin("(", self._comment, immediate=True)
        self._add_builtin("\\", self._line_comment, immediate=True)
        self._add_builtin('."', self._print_string, immediate=True)
        self._add_builtin("[", self._lbracket, immediate=True)
        self._add_builtin("]", self._rbracket)

    def _add_builtin(
        self, name: str, action: Callable, immediate: bool = False
    ) -> None:
        logger.debug("%s (immediate=%s) %s", name, immediate, str(action))
        self.dictionary[name] = Word(action, immediate)

    def _push(self, stack: list[int], value: int, name: str) -> None:
        stack.append(value)
        logger.debug("(%s) push: %s", name, str(value))
        logger.debug("(%s) (compiling:%s) %s", name, self.compiling, stack)

    def _pop(self, stack: list[int], name: str) -> int:
        if not stack:
            raise RuntimeError("Stack underflow")
        value: int = stack.pop()
        logger.debug("(%s) pop:  %s", name, str(value))
        logger.debug("(%s) (compiling:%s) %s", name, self.compiling, stack)
        return value

    def push(self, value: int) -> None:
        self._push(self.stack, value, name="data stack")

    def pop(self) -> int:
        return self._pop(self.stack, name="data stack")

    def loopstack_push(self, value: int) -> None:
        self._push(self.loop_stack, value, name="loop stack")

    def loopstack_pop(self) -> int:
        return self._pop(self.loop_stack, name="loop stack")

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
        self.push(self._forth_flag(op(a, b)))

    def _forth_flag(self, value: bool) -> int:
        return self.FORTH_TRUE if value else self.FORTH_FALSE

    def _iszero(self) -> None:
        self.push(self._forth_flag(self.pop() == 0))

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
        self.stack_depth_at_word_definition = len(self.stack)
        name = self.next_token()
        if not name:
            raise RuntimeError("Expected word name after ':'")
        self.compiling = True
        self.current_word_name = name.upper()
        self.current_word_body = []

    def _semicolon(self) -> None:
        if self.stack_depth_at_word_definition != len(self.stack):
            raise RuntimeError("Stack depth error")
        word = Word(self.current_word_body, immediate=False)
        self.dictionary[self.current_word_name] = word
        self.last_word = word
        self.compiling = False
        self.current_word_name = None
        self.current_word_body = []

    def _emit(self, inst: Instruction) -> None:
        self.current_word_body.append(inst)

    def _here(self) -> None:
        self.push(len(self.current_word_body))

    def _comma(self) -> None:
        self._emit(self.pop())

    def _make_immediate(self) -> None:
        if not self.last_word:
            raise RuntimeError("No word defined yet")
        self.last_word.immediate = True

    def _recurse(self) -> None:
        if self.current_word_name is not None:
            self._emit(self.current_word_name)
        else:
            raise RuntimeError("RECURSE must be used in word definition")

    def _patch(self) -> None:
        addr = self.pop()
        val = self.pop()
        self.current_word_body[addr] = val

    def _read_compile_target(self) -> Word:
        if not self.commenting or self.current_word_name is None:
            raise RuntimeError("Compile-only word")
        name = self.next_token()
        if name is None:
            raise RuntimeError("Execpted word name")
        word = self.dictionary.get(name.upper())
        if word is None:
            raise RuntimeError(f"Unknown word: {name}")
        return word

    def _postpone(self) -> None:
        word = self._read_compile_target()

        if word.immediate:
            self._emit(word)
        else:
            self._emit(Word(partial(self._emit, word)))

    def _lbracket(self) -> None:
        self.compiling = False

    def _rbracket(self) -> None:
        self.compiling = True

    def _literal(self) -> None:
        val = self.pop()
        self._emit(str(val))

    def _variable(self) -> None:
        name = self.next_token()
        if not name:
            raise RuntimeError("Expected variable name after 'VARIABLE'")
        addr = len(self.memory)
        self.memory.append(0)
        self.dictionary[name.upper()] = Word(partial(self.push, addr))

    def _fetch(self) -> None:
        addr = self.pop()
        self.push(self.memory[addr])

    def _store(self) -> None:
        addr = self.pop()
        val = self.pop()
        self.memory[addr] = val

    def _comment(self) -> None:
        self.commenting = True

    def _line_comment(self) -> None:
        self.pos = len(self.tokens)

    def _dot(self) -> None:
        print(self.pop(), end="")

    def _dot_s(self) -> None:
        print(f"<{len(self.stack)}> {self.stack}", end=" ")

    def _print_string(self) -> None:
        logger.debug("print strings")
        string_tokens: list[str] = []
        while (token := self.next_token()) is not None:
            if token.endswith('"'):
                string_tokens.append(token[:-1])
                break
            string_tokens.append(token)
        output_str = " ".join(string_tokens)
        logger.debug("output_str=%s", output_str)
        action = partial(print, output_str, end="")
        if self.compiling:
            self._emit(Word(action))
        else:
            action()

    def execute_word(self, word: Word) -> None:
        if callable(word.action):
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
                elif isinstance(inst, str):
                    self._exec_token(inst)
                elif isinstance(inst, Word):
                    self.execute_word(inst)
                elif isinstance(inst, int):
                    raise RuntimeError("Unexpected int in the stack")
                else:
                    raise RuntimeError("Unknown type of data in the stack")

    def _exec_token(self, token: str | Word) -> None:
        logger.debug("exec token:%s", token)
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
                    self.push(int(token, 0))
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
                        self._emit(word)
                else:
                    self._emit(token)
            else:
                self._exec_token(token)
