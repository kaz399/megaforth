#
# runner.py
#
# Copyright 2026 Yabe Kazuhiro
#

import fileinput
from logging import getLogger

from .vm import ForthError, ForthInterpreter

logger = getLogger(__name__)


def repl() -> int:
    forth = ForthInterpreter()
    print("Megaforth (Ctrl+C or 'BYE' to exit)")
    while True:
        try:
            mode = "C" if forth.compiling else "N"
            line = input(f"[{mode}:{len(forth.stack)}]> ")
            if line.strip().upper() == "BYE":
                break
            forth.eval(line)
            print("ok")
        except ForthError as e:
            print(f"Forth Error: {e}")
            forth.reset_vm()
            continue
        except ValueError as e:
            print(f"Error: {e}")
            forth.compiling = False
        except (KeyboardInterrupt, EOFError):
            print()
            break
    return 0


def run_files(paths: list[str]) -> int:
    forth = ForthInterpreter()
    with fileinput.input(files=paths) as files:
        try:
            for line in files:
                logger.debug("< %s", line)
                forth.eval(line)
        except (ForthError, ValueError) as e:
            logger.error("Error in %s:%d %s", files.filename(), files.filelineno(), e)
            return 1
        except OSError as e:
            logger.error("%s", e)
            return 1
        except (KeyboardInterrupt, EOFError):
            logger.error("interrupt")
            return 1
        if forth.compiling:
            logger.error(
                "compile mode error in %s:%d", files.filename(), files.filelineno()
            )
            return 1
        if forth.commenting:
            logger.error(
                "file ends within comment block in %s:%d",
                files.filename(),
                files.filelineno(),
            )
            return 1
    return 0
