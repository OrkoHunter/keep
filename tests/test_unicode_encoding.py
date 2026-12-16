import builtins
import io
import json
import os
import sys
import types
from unittest.mock import patch

try:
    import terminaltables3  # noqa: F401
except ImportError:
    _stub = types.ModuleType("terminaltables3")

    class _AsciiTable:
        def __init__(self, table_data):
            self.table_data = table_data
            self.table_width = 80
            self.inner_row_border = False
            self.table = "\n".join(" | ".join(row) for row in table_data)

    _stub.AsciiTable = _AsciiTable
    sys.modules["terminaltables3"] = _stub

from keep import cli, utils
from keep.commands import cmd_completion, cmd_grep, cmd_rm, cmd_run


NON_ASCII_CMD = "\u2570\u2500\u00b1 python slack_bot.py 2>&1 | tee /tmp/slack.log"
NON_ASCII_DESC = "Log output \u2014 console and file"


def test_rm_with_non_ascii_command_on_ascii_stream(tmp_path):
    with patch.object(utils, "dir_path", str(tmp_path)):
        utils.save_command(NON_ASCII_CMD, NON_ASCII_DESC, "")
        old_out, old_err, old_in = sys.stdout, sys.stderr, sys.stdin
        out_buf, err_buf = io.BytesIO(), io.BytesIO()
        sys.stdout = io.TextIOWrapper(out_buf, encoding="ascii")
        sys.stderr = io.TextIOWrapper(err_buf, encoding="ascii")
        sys.stdin = io.StringIO("y\n")
        try:
            cmd_rm.cli(["slack_bot"], standalone_mode=False)
        finally:
            sys.stdout, sys.stderr, sys.stdin = old_out, old_err, old_in
        assert utils.read_commands() == {}


def test_run_confirm_with_non_ascii_command_on_ascii_stream(tmp_path):
    with patch.object(utils, "dir_path", str(tmp_path)), patch(
        "os.system"
    ) as mock_sys:
        utils.save_command(NON_ASCII_CMD, NON_ASCII_DESC, "")
        old_out, old_err, old_in = sys.stdout, sys.stderr, sys.stdin
        out_buf, err_buf = io.BytesIO(), io.BytesIO()
        sys.stdout = io.TextIOWrapper(out_buf, encoding="ascii")
        sys.stderr = io.TextIOWrapper(err_buf, encoding="ascii")
        sys.stdin = io.StringIO("y\n")
        try:
            cmd_run.cli(["slack_bot"], standalone_mode=False)
        finally:
            sys.stdout, sys.stderr, sys.stdin = old_out, old_err, old_in
        mock_sys.assert_called_once_with(NON_ASCII_CMD)


def test_list_and_completion_with_non_ascii_command_on_ascii_stream(tmp_path):
    with patch.object(utils, "dir_path", str(tmp_path)):
        utils.save_command(NON_ASCII_CMD, NON_ASCII_DESC, "")
        old_out = sys.stdout
        out_buf = io.BytesIO()
        sys.stdout = io.TextIOWrapper(out_buf, encoding="ascii")
        try:
            utils.list_commands(None)
            cmd_completion.cli(["--zsh"], standalone_mode=False)
            cmd_completion.cli(["--bash"], standalone_mode=False)
        finally:
            sys.stdout = old_out


def test_context_log_with_non_ascii_on_ascii_stderr():
    old_err = sys.stderr
    err_buf = io.BytesIO()
    wrapper = io.TextIOWrapper(err_buf, encoding="ascii")
    sys.stderr = wrapper
    try:
        cli.Context().log("Saved %s", NON_ASCII_CMD)
        wrapper.flush()
        output = err_buf.getvalue()
    finally:
        sys.stderr = old_err
        wrapper.detach()
    assert b"python slack_bot.py" in output


def test_grep_and_json_io_use_utf8_encoding(tmp_path):
    json_path = os.path.join(str(tmp_path), "commands.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(
            {NON_ASCII_CMD: {"desc": NON_ASCII_DESC, "alias": ""}},
            f,
            ensure_ascii=False,
        )

    real_open = builtins.open

    def ascii_default_open(file, mode="r", *args, **kwargs):
        if "b" not in mode and "encoding" not in kwargs:
            kwargs["encoding"] = "ascii"
        return real_open(file, mode, *args, **kwargs)

    with patch.object(utils, "dir_path", str(tmp_path)), patch(
        "builtins.open", side_effect=ascii_default_open
    ):
        old_out = sys.stdout
        out_buf = io.BytesIO()
        wrapper = io.TextIOWrapper(out_buf, encoding="ascii")
        sys.stdout = wrapper
        try:
            cmd_grep.cli(["python"], standalone_mode=False)
            wrapper.flush()
            output = out_buf.getvalue()
        finally:
            sys.stdout = old_out
            wrapper.detach()
        assert b"python slack_bot.py" in output
