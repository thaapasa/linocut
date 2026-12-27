"""Reading and writing files, with errors that name the file."""

import json
import os

from linocut.errors import LinocutError


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def read_text(path):
    try:
        return read_bytes(path).decode("utf-8-sig")
    except UnicodeDecodeError:
        raise LinocutError(f"{path} is not a UTF-8 text file") from None


def read_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise LinocutError(f"{path} is not valid JSON: {e}") from None


def write_bytes(path, data):
    """Writes a file, and creates its folder if it is missing."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def write_text(path, text):
    write_bytes(path, text.encode())


def same_file(a, b):
    """Tells if two paths point to the same file. The files may be missing."""
    if os.path.exists(a) and os.path.exists(b):
        return os.path.samefile(a, b)
    return os.path.realpath(a) == os.path.realpath(b)
