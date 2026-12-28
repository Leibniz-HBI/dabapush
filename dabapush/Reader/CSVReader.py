"""Read CSV files as records keyed by column name."""

import csv
from pathlib import Path
from typing import Iterator

from ..Configuration.ReaderConfiguration import ReaderConfiguration
from ..Record import Record
from .Reader import FileReader


def _read_rows(path: Path, delimiter: str) -> Iterator[dict[str, str]]:
    """Read one file, reporting malformed records with their source location."""
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file, delimiter=delimiter, strict=True)
        rows = (row for row in reader if row)
        try:
            header = next(rows, None)
            if header is None:
                return
            if len(set(header)) != len(header):
                raise ValueError(f"{path}:{reader.line_num}: duplicate column names")

            for row in rows:
                if len(row) != len(header):
                    raise ValueError(
                        f"{path}:{reader.line_num}: expected {len(header)} columns, "
                        f"got {len(row)}"
                    )
                yield dict(zip(header, row))
        except csv.Error as exc:
            raise ValueError(f"{path}:{reader.line_num}: {exc}") from exc


class CSVReader(FileReader):
    """Read each matching file using its own header."""

    config: "CSVReaderConfiguration"

    def read(self) -> Iterator[Record]:
        """Yield one record for each non-blank data row."""
        for file_record in self.records:
            path = file_record.payload
            if path.is_dir():
                continue
            for index, row in enumerate(_read_rows(path, self.config.delimiter)):
                # Keep the source link without retaining every row on the file.
                yield Record(
                    uuid=f"{file_record.uuid}:{index}",
                    payload=row,
                    source=file_record,
                )


class CSVReaderConfiguration(ReaderConfiguration):
    """Configure the input directory, filename pattern and CSV delimiter."""

    yaml_tag = "!dabapush:CSVReaderConfiguration"

    def __init__(
        self,
        name: str,
        id: str | None = None,  # pylint: disable=W0622
        read_path: str = ".",
        pattern: str = "*.csv",
        delimiter: str = ",",
    ) -> None:
        super().__init__(name, id=id, read_path=read_path, pattern=pattern)
        self.delimiter = delimiter

    def get_instance(self) -> CSVReader:
        """Create a reader with these settings."""
        return CSVReader(self)
