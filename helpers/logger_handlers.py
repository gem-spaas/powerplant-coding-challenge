import logging
import pathlib


class CustomHandler(logging.FileHandler):
    def __init__(self, filename: str) -> None:
        path = pathlib.Path(filename)
        if not path.is_absolute():
            path = pathlib.Path(__file__).resolve().parent.parent / path
        path.parent.mkdir(parents=True, exist_ok=True)
        super().__init__(filename=path, encoding="utf-8")
