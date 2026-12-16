import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from rankroll import db
from rankroll.imports import parse_ranking
from rankroll.sources import checked_source, source_path
from rankroll.timeline import build_timeline, select_clip


class ProjectTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)
        self.media = self.work / "Muzyka Łódź"
        self.media.mkdir()
        self.csv = Path("rankroll/demo.csv").read_bytes()
        for name in ("Żółć 3.mp4", "Noc 2.mp4", "Świt 1.mp4"):
            (self.media / name).write_bytes(name.encode())
        probe = patch("rankroll.imports.probe", return_value=15000)
        probe.start()
        self.addCleanup(probe.stop)
        self.clips = parse_ranking(self.csv, self.media)
        self.database = self.work / "test.db"
        db.initialize(self.database)

    def state(self):
        with closing(sqlite3.connect(self.database)) as connection:
            return db.load(connection)

    def test_import(self):
        self.assertEqual([clip.rank for clip in self.clips], [3, 2, 1])
        self.assertEqual(self.clips[1].title, "Ty, ja i noc")
        self.assertEqual(self.clips[0].title, "Żółć")

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError, "2 i 4"):
            parse_ranking(self.csv.replace(b"\n3,", b"\n1,"), self.media)

    def test_gap(self):
        with self.assertRaisesRegex(ValueError, "luk"):
            build_timeline(self.clips[:2])

    def test_bounds(self):
        clip = self.clips[0]
        self.assertEqual(select_clip(clip, 14000, 1000).start_ms, 14000)
        for start, duration in [(-1, 2000), (0, 0), (0, 15001), (14001, 1000)]:
            with self.assertRaises(ValueError):
                select_clip(clip, start, duration)

    def test_outside_media(self):
        (self.media / "link").symlink_to(self.database)
        for name in ["link", "../test.db", str(self.database)]:
            with self.assertRaises(ValueError):
                source_path(self.media, name)

    def test_source_replaced(self):
        clip = self.clips[0]
        (self.media / clip.source).write_bytes(b"new")
        with self.assertRaisesRegex(ValueError, "zmieniło"):
            checked_source(self.media, clip)

    def test_reimport_and_stale_edit(self):
        db.activate(self.database, self.csv, self.clips)
        revision, _ = self.state()
        db.save(self.database, revision, 2, 4000, 5000)
        with self.assertRaises(ValueError):
            db.save(self.database, revision, 2, 0, 1000)
        db.activate(self.database, self.csv, self.clips)
        self.assertEqual(self.state()[1][1].start_ms, 4000)
