import hashlib
import json
import sqlite3
from dataclasses import asdict
from pathlib import Path
from uuid import uuid4

from .timeline import Clip, build_timeline, select_clip


def initialize(database: Path) -> None:
    with sqlite3.connect(database) as connection:
        connection.executescript(Path(__file__).with_name("001.sql").read_text())


def encode(clips: list[Clip]) -> str:
    return json.dumps([asdict(clip) for clip in clips], ensure_ascii=False)


def load(connection: sqlite3.Connection) -> tuple[str, list[Clip]]:
    row = connection.execute("""
        SELECT revision, clips_json FROM active JOIN rankings ON ranking_id = id
    """).fetchone()
    if not row:
        return "", []
    return row[0], build_timeline([Clip(**item) for item in json.loads(row[1])])


def activate(database: Path, data: bytes, clips: list[Clip]) -> None:
    # Identyczny import przywraca wybory. Podmiana pliku tworzy oddzielny projekt.
    digest = hashlib.sha256(data)
    for clip in clips:
        digest.update(clip.fingerprint.encode())
    identifier = digest.hexdigest()
    with sqlite3.connect(database) as connection:
        connection.execute("INSERT OR IGNORE INTO rankings VALUES (?, ?, ?)",
                           (identifier, data, encode(clips)))
        connection.execute("REPLACE INTO active VALUES (1, ?, ?)", (identifier, uuid4().hex))


def save(database: Path, revision: str, rank: int, start_ms: int, duration_ms: int) -> None:
    with sqlite3.connect(database) as connection:
        connection.execute("BEGIN IMMEDIATE")
        current, clips = load(connection)
        if revision != current:
            raise ValueError("Ranking zmienił się w innej karcie. Odśwież stronę.")
        if not any(clip.rank == rank for clip in clips):
            raise ValueError("Nieznane miejsce.")
        updated = [select_clip(clip, start_ms, duration_ms) if clip.rank == rank else clip
                   for clip in clips]
        connection.execute("UPDATE rankings SET clips_json = ? WHERE id = "
                           "(SELECT ranking_id FROM active)", (encode(updated),))
        connection.execute("UPDATE active SET revision = ?", (uuid4().hex,))
