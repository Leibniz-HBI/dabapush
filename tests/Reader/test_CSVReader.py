"""Tests for the CSV reader plug-in."""

import pytest

from dabapush import CSVReaderConfiguration
from dabapush.Dabapush import Dabapush


def test_read_multiple_files(tmp_path):
    """Each file has its own header, source and zero-based row numbers."""
    first = tmp_path / "data.csv"
    first.write_text(
        'id,text\r\n001,"hello, ""world"""\r\n\r\n002,"one\r\ntwo"\r\n',
        encoding="utf-8-sig",
        newline="",
    )
    second = tmp_path / "nested" / "data.csv"
    second.parent.mkdir()
    second.write_text("city,code\n臺北,\n", encoding="utf8")
    (tmp_path / "other.txt").write_text("a\nb\n", encoding="utf8")
    (tmp_path / ".dabapushignore").write_text("skip.csv\n", encoding="utf8")
    (tmp_path / "skip.csv").write_text("a\nb\n", encoding="utf8")

    reader = CSVReaderConfiguration("test", read_path=str(tmp_path)).get_instance()
    records = list(reader.read())
    assert len(records) == 3
    assert {row.uuid: row.payload for row in records} == {
        f"{first}:0": {"id": "001", "text": 'hello, "world"'},
        f"{first}:1": {"id": "002", "text": "one\r\ntwo"},
        f"{second}:0": {"city": "臺北", "code": ""},
    }
    for row in records:
        assert row.source.uuid == row.uuid.rsplit(":", 1)[0]


def test_project_configuration(tmp_path):
    """Look up the reader by name and reload its settings from YAML."""
    data = tmp_path / "input"
    data.mkdir()
    (tmp_path / "outside.txt").write_text("id;value\n13;no\n", encoding="utf8")
    (data / "test.txt").write_text("id;value\n42;yes\n", encoding="utf8")
    (data / "other.csv").write_text("id;value\n99;no\n", encoding="utf8")
    project = Dabapush()
    project.reader_add("CSV", "example")
    project.reader_update(
        "example", {"read_path": "input", "pattern": "*.txt", "delimiter": ";"}
    )
    project.project_write()

    reader = Dabapush().config.readers["example"].get_instance()
    assert [row.payload for row in reader.read()] == [{"id": "42", "value": "yes"}]


def test_empty_files(tmp_path):
    """Ignore directories, empty files and files containing only a header."""
    (tmp_path / "folder.csv").mkdir()
    (tmp_path / "empty.csv").touch()
    (tmp_path / "header.csv").write_text("id,value\n", encoding="utf8")
    reader = CSVReaderConfiguration("test").get_instance()
    assert list(reader.read()) == []


@pytest.mark.parametrize(
    "content, line",
    [("a,a\n1,2\n", 1), ("a,b\n1\n", 2), ("a,b\n1,2,3\n", 2)],
)
def test_invalid_columns(tmp_path, content, line):
    """Reject ambiguous columns instead of silently dropping data."""
    (tmp_path / "invalid.csv").write_text(content, encoding="utf8")
    reader = CSVReaderConfiguration("test").get_instance()
    with pytest.raises(ValueError, match=rf"invalid\.csv:{line}:"):
        list(reader.read())


def test_streaming_rows(tmp_path):
    """Emit complete records before reaching a malformed quoted field."""
    (tmp_path / "broken.csv").write_text('\nid\n001\n"002\n', encoding="utf8")
    rows = CSVReaderConfiguration("test").get_instance().read()
    assert next(rows).payload == {"id": "001"}
    with pytest.raises(ValueError, match=r"broken\.csv:4:"):
        next(rows)
