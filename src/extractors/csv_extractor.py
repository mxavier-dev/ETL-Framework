import csv
from pathlib import Path

from src.extractors.extractor import Extrator


class CSVExtractor(Extrator):
    def extract(self, path: str) -> list[dict]:
        if not Path(path).exists():
            raise FileNotFoundError(f'The file in the path "{path}" not found')
        if Path(path).is_dir():
            raise IsADirectoryError(f"The path {path} is a directory")

        with open(path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            data = list(reader)

        return data
