#
# megaforth.cli.py
#
# Copyright 2026 Yabe Kazuhiro
#

import argparse
import logging
from collections.abc import Sequence

from .aa import catchphrase, tac_com
from .runner import repl, run_files

logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())


def resolve_log_level(*, verbose: bool = False, quiet: bool = False) -> int:
    """Resolve the desired log level from CLI-style flags."""

    if quiet:
        return logging.WARNING
    if verbose:
        return logging.DEBUG
    return logging.INFO


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=catchphrase() + tac_com(ansi=False),
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="verbose mode")
    parser.add_argument("-q", "--quiet", action="store_true", help="quiet mode")
    parser.add_argument("-t", "--tac-com", action="store_true", help="display tac-com")
    parser.add_argument("files", nargs="*", help="input files")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    if args.tac_com:
        print(tac_com() + catchphrase())

    logging.basicConfig(
        level=resolve_log_level(verbose=args.verbose, quiet=args.quiet),
        format="%(asctime)s %(levelname)7s [%(name)s] %(message)s",
    )
    if len(args.files):
        result = run_files(args.files)
    else:
        result = repl()

    return result
