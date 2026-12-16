"""Pełna próba M1 w nowym katalogu, z dwoma uruchomieniami serwera."""
import array
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def api(base: str, route: str, body: dict | bytes | None = None) -> dict:
    data = json.dumps(body).encode() if isinstance(body, dict) else body
    headers = {"Content-Type": "application/json", "X-Rank-Roll": "1"}
    with urlopen(Request(base + "/api/" + route, data, headers), timeout=120) as response:
        return json.load(response)


@contextmanager
def server(work: Path):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    env = dict(os.environ, RR_WORK=str(work), RR_EXPORTS=str(work / "Filmy Łódź"), RR_PORT=str(port))
    env.pop("RR_MEDIA", None)
    process = subprocess.Popen(["bash", "run.sh"], cwd=ROOT, env=env)
    try:
        for _ in range(300):
            if process.poll() is not None:
                raise RuntimeError("Serwer nie wystartował")
            try:
                api(base, "state")
                break
            except OSError:
                time.sleep(.1)
        else:
            raise TimeoutError("Serwer nie odpowiada")
        yield base
    finally:
        process.terminate()
        process.wait(timeout=10)


def sample(path: Path, second: int, *args: str) -> bytes:
    return subprocess.check_output(["ffmpeg", "-v", "error", "-ss", str(second),
                                    "-i", str(path), *args, "pipe:1"])


def clock(path: Path, second: int) -> bytes:
    return sample(path, second, "-frames:v", "1", "-vf", "crop=880:134:200:246",
                  "-pix_fmt", "gray", "-f", "rawvideo")


def check_movie(path: Path, plan: dict) -> None:
    report = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)]))
    video, audio = report["streams"]
    assert video["codec_name"] == "h264" and video["nb_frames"] == "360"
    assert audio["codec_name"] == "aac" and audio["sample_rate"] == "48000" and audio["channels"] == 2
    assert abs(float(report["format"]["duration"]) - 12) <= .1
    print(path, report["format"]["duration"], "s", path.stat().st_size, "B")
    for clip, second, color, tone in zip(plan["clips"], [1, 4, 8],
                                         [(8,100,92), (49,53,114), (128,51,66)], [330,440,660]):
        pixel = sample(path, second, "-frames:v", "1", "-vf", "crop=2:2:20:20",
                       "-pix_fmt", "rgb24", "-f", "rawvideo")[:3]
        assert all(abs(a-b) < 8 for a,b in zip(pixel, color, strict=True))
        pcm = array.array("h", sample(path, second, "-t", "0.5", "-ac", "1", "-f", "s16le"))
        # Dwa przejścia przez zero na okres, pomiar przez pół sekundy.
        hz = sum((a < 0) != (b < 0) for a,b in zip(pcm, pcm[1:]))
        assert max(pcm) > 500 and abs(hz - tone) <= 3
        expected_second = clip["start_ms"] // 1000 + 1
        reference = clock(Path(plan["media"]) / clip["source"], expected_second)
        actual = clock(path, second)
        difference = sum(abs(a-b) for a,b in zip(reference, actual, strict=True)) / len(actual)
        assert difference < 1, difference
        print(clip["rank"], list(pixel), hz, "Hz, zegar", expected_second, "s, MAE", round(difference, 3))


def run(work: Path) -> None:
    with server(work) as base:
        plan = api(base, "import", (ROOT / "rankroll/demo.csv").read_bytes())
        for rank, start, duration in [(3,1,3), (2,2,4), (1,3,5)]:
            plan = api(base, "save", dict(revision=plan["revision"], rank=rank,
                                           start_ms=start*1000, duration_ms=duration*1000))
    with server(work) as base:
        assert api(base, "state") == plan
        assert plan["total_ms"] == 12000
        assert [c["rank"] for c in plan["clips"]] == [3,2,1]
        first = Path(api(base, "export", dict(revision=plan["revision"]))["path"])
        check_movie(first, plan)
        plan = api(base, "save", dict(revision=plan["revision"], rank=3, start_ms=3000, duration_ms=3000))
        second = Path(api(base, "export", dict(revision=plan["revision"]))["path"])
        check_movie(second, plan)
        assert first != second and clock(first, 1) != clock(second, 1)
        with urlopen(base + "/files/" + second.name + "?download=true") as response:
            assert response.read() == second.read_bytes()


if __name__ == "__main__":
    directory = tempfile.mkdtemp(prefix="Próba Łódź ", dir=ROOT / ".local" if (ROOT / ".local").exists() else None)
    run(Path(directory))
