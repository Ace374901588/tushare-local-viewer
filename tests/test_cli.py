from __future__ import annotations

import pytest

from tushare_viewer.cli import main


def test_main_help_exits_successfully(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--help"])

    assert exc.value.code == 0
    assert "TuShare Local Viewer" in capsys.readouterr().out


def test_unknown_command_exits_with_error() -> None:
    with pytest.raises(SystemExit) as exc:
        main(["unknown"])

    assert exc.value.code == 2


def test_registry_without_subcommand_exits_with_error() -> None:
    with pytest.raises(SystemExit) as exc:
        main(["registry"])

    assert exc.value.code == 2
