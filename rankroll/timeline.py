from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Clip:
    rank: int
    artist: str
    title: str
    version: str
    source: str
    start_ms: int
    duration_ms: int
    source_duration_ms: int
    fingerprint: str


def select_clip(clip: Clip, start_ms: int, duration_ms: int) -> Clip:
    """Koniec przedziału jest wyłączny, więc może wypaść na końcu źródła."""
    if start_ms < 0 or duration_ms <= 0 or start_ms + duration_ms > clip.source_duration_ms:
        raise ValueError(f"Miejsce {clip.rank}. Wybierz dodatnią długość i zakres "
                         f"od 0 do {clip.source_duration_ms / 1000:g} s.")
    return replace(clip, start_ms=start_ms, duration_ms=duration_ms)


def build_timeline(clips: list[Clip]) -> list[Clip]:
    if not clips:
        raise ValueError("Najpierw wczytaj ranking.")
    ordered = sorted(clips, key=lambda clip: clip.rank, reverse=True)
    if [clip.rank for clip in ordered] != list(range(len(clips), 0, -1)):
        raise ValueError("Wymagane są kolejne miejsca od 1 bez luk.")
    return [select_clip(clip, clip.start_ms, clip.duration_ms) for clip in ordered]
