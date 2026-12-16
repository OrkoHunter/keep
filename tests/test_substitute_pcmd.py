import sys
import types
from unittest.mock import patch

import pytest
from click.testing import CliRunner

try:
    import terminaltables3  # noqa: F401
except ImportError:
    _stub = types.ModuleType("terminaltables3")
    _stub.AsciiTable = object
    sys.modules["terminaltables3"] = _stub

from keep import utils
from keep.commands import cmd_run


def test_substitute_pcmd_preserves_shell_dollar_expressions():
    cmd = (
        'sh -c "$(curl -fsSL '
        'https://raw.githubusercontent.com/robbyrussell/oh-my-zsh/master/tools/install.sh)"'
    )
    pcmd = utils.create_pcmd(cmd)
    assert utils.substitute_pcmd(pcmd, {}, safe=False) == cmd


def test_substitute_pcmd_preserves_nested_subshell_and_substitutes_params():
    cmd = "echo $(date) $msg && awk '{print $1}' file.txt"
    pcmd = utils.create_pcmd(cmd)
    assert utils.substitute_pcmd(pcmd, {"msg": "hello"}, safe=False) == (
        "echo $(date) hello && awk '{print $1}' file.txt"
    )


def test_substitute_pcmd_keeps_escaped_dollar_and_missing_param_error():
    escaped_pcmd = utils.create_pcmd('sh -c "$$(echo ok)"')
    assert utils.substitute_pcmd(escaped_pcmd, {}, safe=False) == 'sh -c "$(echo ok)"'

    param_pcmd = utils.create_pcmd("echo $missing $(pwd)")
    with pytest.raises(KeyError):
        utils.substitute_pcmd(param_pcmd, {}, safe=False)
    assert utils.substitute_pcmd(param_pcmd, {}, safe=True) == "echo $missing $(pwd)"


def test_run_cli_executes_command_with_subshell_syntax():
    cmd = (
        "kubectl -n kubernetes-dashboard get secret "
        "$(kubectl -n kubernetes-dashboard get sa/admin "
        '-o jsonpath="{.secrets[0].name}")'
    )
    commands = {cmd: {"desc": "get dashboard secret", "alias": ""}}
    runner = CliRunner()
    with patch.object(utils, "read_commands", return_value=commands), patch(
        "os.system"
    ) as mock_system:
        result = runner.invoke(cmd_run.cli, ["dashboard", "-n"])
    assert result.exit_code == 0, result.output
    mock_system.assert_called_once_with(cmd)
