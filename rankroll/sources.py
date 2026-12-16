import hashlib
from pathlib import Path

from .timeline import Clip


def source_path(media: Path, source: str) -> Path:
    relative = Path(source)
    path = (media / relative).resolve()
    if relative.is_absolute() or not path.is_relative_to(media.resolve()):
        raise ValueError("Podaj ścieżkę względną wewnątrz folderu mediów.")
    if not path.is_file():
        raise ValueError(f"Brak pliku w folderze mediów: {source}")
    if path.suffix.lower() not in {".mp4", ".mov", ".m4a", ".wav", ".mp3", ".flac", ".aac",
                                   ".mkv", ".webm", ".ogg"}:
        raise ValueError(f"Nieobsługiwane rozszerzenie pliku: {path.name}")
    return path


def fingerprint(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def checked_source(media: Path, clip: Clip) -> Path:
    path = source_path(media, clip.source)
    # Zmienione intro mogłoby przesunąć muzykę względem zatwierdzonego zakresu.
    if fingerprint(path) != clip.fingerprint:
        raise ValueError("Źródło zmieniło się. Wczytaj CSV ponownie i sprawdź fragment.")
    return path
