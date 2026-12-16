import sys
import types
from unittest.mock import patch

from click.testing import CliRunner

try:
    import terminaltables3  # noqa: F401
except ImportError:
    _stub = types.ModuleType("terminaltables3")
    _stub.AsciiTable = object
    sys.modules["terminaltables3"] = _stub

from keep import utils
from keep.commands import cmd_run


def test_run_warns_on_export_command():
    cmd = "export CDPATH=.:~/Documents/programming_projects/"
    commands = {cmd: {"desc": "Set CDPATH", "alias": "set"}}
    runner = CliRunner()
    with patch.object(utils, "read_commands", return_value=commands), patch(
        "os.system"
    ) as mock_system:
        result = runner.invoke(cmd_run.cli, ["set", "-n"])
    assert result.exit_code == 0
    mock_system.assert_called_once_with(cmd)
    lowered = result.output.lower()
    assert "export" in lowered
    assert "subshell" in lowered or "parent shell" in lowered


def test_run_does_not_warn_for_non_export_commands():
    commands = {
        "echo export": {"desc": "print word", "alias": ""},
        "export_tool --run": {"desc": "run tool", "alias": ""},
    }
    runner = CliRunner()
    for pattern in ("echo", "export_tool"):
        with patch.object(utils, "read_commands", return_value=commands), patch(
            "os.system"
        ):
            result = runner.invoke(cmd_run.cli, [pattern, "-n"])
        assert result.exit_code == 0
        assert "warning" not in result.output.lower()
