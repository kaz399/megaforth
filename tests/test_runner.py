from pathlib import Path

import pytest

from megaforth import cli
from megaforth.runner import run_files


def test_run_files_executes_single_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    script = tmp_path / "calc.fth"
    script.write_text("2 3 + .\n", encoding="utf-8")

    exit_code = run_files([str(script)])

    assert exit_code == 0
    assert capsys.readouterr().out == "5 "


def test_run_files_shares_interpreter_state_across_multiple_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    lib = tmp_path / "lib.fth"
    lib.write_text(": SQUARE ( n -- n^2 )\n  DUP * ;\n", encoding="utf-8")

    main_file = tmp_path / "main.fth"
    main_file.write_text("6 SQUARE .\n", encoding="utf-8")

    exit_code = run_files([str(lib), str(main_file)])

    assert exit_code == 0
    assert capsys.readouterr().out == "36 "


def test_run_files_supports_multiline_comments(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    script = tmp_path / "comments.fth"
    script.write_text(
        "( multiline\n  comment block\n  with unknown_word ) 4 5 * .\n",
        encoding="utf-8",
    )

    exit_code = run_files([str(script)])

    assert exit_code == 0
    assert capsys.readouterr().out == "20 "


def test_run_files_returns_error_on_missing_file(tmp_path: Path) -> None:
    missing = tmp_path / "does_not_exist.fth"

    exit_code = run_files([str(missing)])

    assert exit_code == 1


def test_run_files_returns_error_on_runtime_error(tmp_path: Path) -> None:
    script = tmp_path / "bad.fth"
    script.write_text("UNKNOWN_WORD\n", encoding="utf-8")

    exit_code = run_files([str(script)])

    assert exit_code == 1


def test_run_files_returns_error_on_unclosed_compilation(tmp_path: Path) -> None:
    script = tmp_path / "unclosed_def.fth"
    script.write_text(": BROKEN 1 2 +\n", encoding="utf-8")

    exit_code = run_files([str(script)])

    assert exit_code == 1


def test_run_files_returns_error_on_unclosed_comment(tmp_path: Path) -> None:
    script = tmp_path / "unclosed_comment.fth"
    script.write_text("1 2 + ( never closed\n", encoding="utf-8")

    exit_code = run_files([str(script)])

    assert exit_code == 1


def test_cli_main_runs_files_when_paths_given(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    script = tmp_path / "hello.fth"
    script.write_text("10 20 + .\n", encoding="utf-8")

    exit_code = cli.main([str(script)])

    assert exit_code == 0
    assert capsys.readouterr().out == "30 "


def test_cli_main_invokes_repl_when_no_files_given(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    called = False

    def fake_repl() -> int:
        nonlocal called
        called = True
        return 0

    monkeypatch.setattr(cli, "repl", fake_repl)

    exit_code = cli.main([])

    assert exit_code == 0
    assert called is True
