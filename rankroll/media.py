"""Lokalny montaż krótkiego rankingu na CPU."""

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from .sources import checked_source
from .timeline import Clip

FONTS = Path("/usr/share/fonts/truetype/dejavu")
BOLD = FONTS / "DejaVuSans-Bold.ttf"
MONO = FONTS / "DejaVuSansMono-Bold.ttf"
# Listy odtwarzania mogłyby wskazać pliki spoza katalogu mediów.
LOCAL_INPUT = ["-protocol_whitelist", "file", "-format_whitelist", "mov,wav,flac,mp3,aac,matroska,ogg"]
ENCODE = [
    "-c:v", "libx264", "-threads", "4", "-preset", "veryfast", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-ar", "48000", "-ac", "2", "-movflags", "+faststart",
]
FFMPEG = ["ffmpeg", "-v", "error", "-nostdin", "-n"]


def _run(arguments: list[str], cwd: Path | None = None) -> str:
    try:
        result = subprocess.run(arguments, cwd=cwd, capture_output=True, check=True,
                                text=True, errors="replace", timeout=600)
    except FileNotFoundError as error:
        raise ValueError(f"Nie znaleziono {arguments[0]}. Sprawdź instalację i PATH.") from error
    except subprocess.TimeoutExpired as error:
        raise ValueError(f"{arguments[0]} przekroczył limit 10 minut.") from error
    except subprocess.CalledProcessError as error:
        raise ValueError(f"Błąd {arguments[0]} przy odczycie lub kodowaniu pliku: "
                         f"{error.stderr[:300]}") from error
    return result.stdout


@dataclass(frozen=True)
class MediaInfo:
    duration_ms: int
    audio_codec: str
    video_codec: str | None
    video_ms: int | None
    container_ms: int | None


def _duration_ms(record: dict) -> int | None:
    if "duration" not in record:
        return None
    return round(float(record["duration"]) * 1000)


def _inspect(path: Path) -> MediaInfo:
    data = json.loads(_run([
        "ffprobe", "-v", "error", *LOCAL_INPUT, "-show_entries",
        "stream=codec_type,duration,codec_name:stream_disposition=attached_pic:format=duration",
        "-of", "json", str(path.resolve()),
    ]))
    streams = data["streams"]
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    if not audio:
        raise ValueError(f"Brak dźwięku w {path.name}. Wybierz inne nagranie.")
    # Okładka osadzona w MP3 nie jest ruchomym obrazem.
    video = next((s for s in streams if s["codec_type"] == "video"
                  and not s["disposition"]["attached_pic"]), None)
    try:
        container_ms = _duration_ms(data["format"])
        duration_ms = _duration_ms(audio) or container_ms
        video_ms = _duration_ms(video) if video else None
    except (KeyError, ValueError, OverflowError) as error:
        raise ValueError(f"Nieznana długość pliku {path.name}.") from error
    if not duration_ms or duration_ms <= 0:
        raise ValueError(f"Plik {path.name} jest pusty.")
    return MediaInfo(duration_ms, audio["codec_name"], video["codec_name"] if video else None,
                     video_ms, container_ms)


def probe(path: Path) -> int:
    """Dostępny czas ścieżki audio w milisekundach."""
    return _inspect(path).duration_ms


def generate_demo(media: Path) -> None:
    """Każdy ton, kolor i zegar można odczytać z gotowego filmu."""
    media.mkdir(parents=True, exist_ok=True)
    for name, color, frequency in [
        ("Świt 1.mp4", "803342", 660),
        ("Noc 2.mp4", "313572", 440),
        ("Żółć 3.mp4", "08645C", 330),
    ]:
        target = media / name
        if target.exists():
            continue
        overlay = (
            f"drawtext=fontfile={BOLD}:text='CZAS ŹRÓDŁA':fontcolor=white@0.8:"
            "fontsize=24:x=(w-tw)/2:y=207,"
            f"drawtext=fontfile={MONO}:text='%{{pts\\:hms}}':fontcolor=white:"
            "fontsize=90:x=(w-tw)/2:y=312-th/2"
        )
        with TemporaryDirectory(dir=media) as scratch:
            draft = Path(scratch) / "demo.mp4"
            _run([
                *FFMPEG, "-f", "lavfi", "-i", f"color=c=0x{color}:s=1280x720:r=30:d=15",
                "-f", "lavfi", "-i", f"sine=frequency={frequency}:sample_rate=48000:duration=15",
                "-vf", overlay, *ENCODE, str(draft),
            ])
            target.hardlink_to(draft)


def _caption(index: int, clip: Clip, scratch: Path) -> str:
    # Tekst CSV nie trafia do składni filtrów, nawet gdy zawiera %, : lub apostrof.
    filters = [
        "drawbox=x=48:y=510:w=1184:h=162:color=0x10141F@0.90:t=fill",
        f"drawtext=fontfile={BOLD}:text='{clip.rank}':fontsize=78:fontcolor=0xB8FFD7:"
        "x=139-tw/2:y=591-th/2",
        "drawbox=x=226:y=544:w=2:h=94:color=white@0.3:t=fill",
    ]
    for field, text, y, size, color in [
        ("artist", clip.artist, 555, 32, "0xB8FFD7"),
        ("title", clip.title, 612, 52, "white"),
    ]:
        filename = f"{index}-{field}.txt"
        (scratch / filename).write_text(" ".join(text.split()), encoding="utf-8")
        filters.append(
            f"drawtext=fontfile={BOLD}:textfile={filename}:expansion=none:"
            f"fontsize={size}:fontcolor={color}:x=266:y={y}-th/2"
        )
    return ",".join(filters)


def _video_filter(index: int, has_video: bool, frames: int, caption: str) -> str:
    if has_video:
        # Kwadratowe piksele i pasy zachowują proporcje także dla starszych klipów.
        image = (
            f"[{index}:V:0]fps=30,scale=1280:720:force_original_aspect_ratio=decrease:"
            "force_divisible_by=2:reset_sar=1,pad=1280:720:(ow-iw)/2:(oh-ih)/2,"
            "tpad=stop_mode=clone:stop=-1"
        )
    else:
        image = "color=c=0x273753:s=1280x720:r=30"
    return (f"{image},trim=end_frame={frames},setpts=PTS-STARTPTS,"
            f"format=yuv420p,{caption}[v{index}]")


def _encode(clips: list[Clip], media: Path, scratch: Path) -> Path:
    inputs = []
    filters = []
    elapsed_ms = 0
    previous_frame = 0
    for index, clip in enumerate(clips):
        path = checked_source(media, clip)
        info = _inspect(path)
        inputs.extend([
            *LOCAL_INPUT, "-threads", "2", "-ss", f"{clip.start_ms}ms",
            "-t", f"{clip.duration_ms}ms", "-i", str(path),
        ])
        # Zaokrąglamy granice na całej osi czasu, by błędy kolejnych cięć nie narastały.
        elapsed_ms += clip.duration_ms
        next_frame = round(elapsed_ms * 30 / 1000)
        if next_frame <= previous_frame:
            raise ValueError(f"Miejsce {clip.rank}. Wydłuż fragment do co najmniej 34 ms.")
        caption = _caption(index, clip, scratch)
        filters.append(_video_filter(index, bool(info.video_codec), next_frame - previous_frame, caption))
        previous_frame = next_frame
        filters.append(
            f"[{index}:a:0]aresample=48000,aformat=channel_layouts=stereo,"
            f"atrim=end_sample={clip.duration_ms * 48},asetpts=PTS-STARTPTS[a{index}]"
        )

    for label, options in [("v", "v=1:a=0"), ("a", "v=0:a=1")]:
        segments = "".join(f"[{label}{i}]" for i in range(len(clips)))
        filters.append(f"{segments}concat=n={len(clips)}:{options}[{label}]")
    _run([
        *FFMPEG, *inputs, "-filter_complex_threads", "4", "-filter_complex", ";".join(filters),
        "-map", "[v]", "-map", "[a]", "-r", "30", *ENCODE, "draft.mp4",
    ], cwd=scratch)
    return scratch / "draft.mp4"


def render_video(clips: list[Clip], media: Path, exports: Path) -> Path:
    """Publikuj pod nową nazwą dopiero po sprawdzeniu obu ścieżek."""
    if not clips:
        raise ValueError("Najpierw wczytaj ranking.")
    try:
        exports.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=exports) as directory:
            draft = _encode(clips, media, Path(directory))
            result = _inspect(draft)
            expected_ms = sum(clip.duration_ms for clip in clips)
            durations = (result.duration_ms, result.video_ms, result.container_ms)
            if (result.video_codec != "h264" or result.audio_codec != "aac"
                    or any(ms is None or abs(ms - expected_ms) > 100 for ms in durations)):
                raise ValueError("Niepoprawny czas lub kodeki filmu. Sprawdź źródła.")
            target = exports / f"Ranking_{uuid4().hex}.mp4"
            return draft.rename(target)
    except OSError as error:
        raise ValueError(f"Sprawdź katalog eksportów, uprawnienia i wolne miejsce: {error}") from error
