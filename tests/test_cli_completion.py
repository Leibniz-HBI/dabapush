"""Exercise configuration completion through Click's shell interface."""

from pathlib import Path

import pytest
from click.shell_completion import BashComplete

from dabapush.cli.main import cli
from dabapush.Dabapush import Dabapush


def complete(args, incomplete=""):
    shell = BashComplete(cli, {}, "dabapush", "_DABAPUSH_COMPLETE")
    return [item.value for item in shell.get_completions(args.split(), incomplete)]


def test_add_completes_parameters_for_the_selected_plugin():
    assert complete("reader add JSON daily -p") == [
        "read_path=",
        "pattern=",
        "flatten_dicts=",
    ]
    assert complete("writer add CSV daily --parameter", "ch") == ["chunk_size="]
    assert complete("reader add JSON daily -p pattern=*.json -p", "pa") == []
    assert complete("reader add JSON daily -p", "pattern=") == []
    assert not Path("dabapush.yml").exists()


def test_configure_uses_the_named_reader_or_writer_without_modifying_the_project():
    project = Dabapush()
    project.reader_add("JSON", "daily")
    project.writer_add("CSV", "daily")
    project.project_write()
    before = Path("dabapush.yml").read_bytes()

    assert complete("reader configure daily --parameter", "pa") == ["pattern="]
    assert complete("writer configure daily -p", "pa") == ["path="]
    assert complete("reader configure unknown -p") == []
    assert Path("dabapush.yml").read_bytes() == before


@pytest.mark.parametrize(
    "args", ["reader add -p", "reader add unknown daily -p", "writer configure daily -p"]
)
def test_unknown_plugin_or_missing_project_has_no_completions(args):
    assert complete(args) == []


def test_incomplete_project_has_no_completions():
    Path("dabapush.yml").write_text("readers: [", encoding="utf8")
    assert complete("reader configure daily -p") == []
