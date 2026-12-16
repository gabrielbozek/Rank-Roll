import csv
from io import StringIO
from pathlib import Path

from .media import probe
from .sources import fingerprint, source_path
from .timeline import Clip, build_timeline


def parse_ranking(data: bytes, media: Path) -> list[Clip]:
    try:
        reader = csv.DictReader(StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
        if reader.fieldnames != ["rank", "artist", "title", "version", "source"]:
            raise ValueError("Oczekiwany nagłówek CSV: rank,artist,title,version,source")
        clips = []
        lines = {}
        for row in reader:
            line = reader.line_num
            if None in row or not all((row[key] or "").strip() for key in
                                      ("rank", "artist", "title", "source")):
                raise ValueError(f"Wiersz {line}. Sprawdź liczbę kolumn i wymagane pola.")
            try:
                rank = int(row["rank"])
            except ValueError:
                raise ValueError(f"Wiersz {line}. Miejsce musi być liczbą całkowitą.") from None
            if rank in lines:
                raise ValueError(f"Miejsce {rank} powtarza się w wierszach {lines[rank]} i {line}.")
            lines[rank] = line
            try:
                path = source_path(media, row["source"])
                length = probe(path)
            except ValueError as error:
                raise ValueError(f"Wiersz {line}. {error}") from error
            clips.append(Clip(rank, row["artist"], row["title"], row["version"],
                              row["source"], 0, min(3000, length), length, fingerprint(path)))
        return build_timeline(clips)
    except (UnicodeDecodeError, csv.Error) as error:
        raise ValueError("Sprawdź kodowanie UTF-8 i cudzysłowy CSV.") from error
