"""Online SQLite backup and offline verification. Never overwrite an existing file."""

import argparse
import hashlib
import os
from pathlib import Path
import sqlite3
from contextlib import closing


def check(connection):
    if connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise ValueError("SQLite integrity check failed")
    count = 0
    for expected, raw in connection.execute("SELECT checksum,body FROM versions"):
        if expected != hashlib.sha256(raw).hexdigest():
            raise ValueError("Original digest mismatch")
        count += 1
    if connection.execute("""SELECT 1 FROM chunks LEFT JOIN embeddings
        USING(id,version,page,section) WHERE vec IS NULL OR length(vec)!=768 LIMIT 1""").fetchone():
        raise ValueError("Missing or invalid search vectors")
    return count


def backup(source, destination):
    src = Path(source).resolve(strict=True)
    dest = Path(destination)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(dest, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    with (
        closing(sqlite3.connect(src.as_uri() + "?mode=ro", uri=True)) as current,
        closing(sqlite3.connect(dest)) as copy,
    ):
        current.backup(copy)
        return check(copy)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("destination")
    args = parser.parse_args()
    print("Verified original files:", backup(args.source, args.destination))
