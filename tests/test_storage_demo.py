import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))

import storage_demo  # noqa: E402


class StorageDemoTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_upload_download_list(self):
        src = self.root / "a.txt"
        src.write_bytes(b"hello")
        bucket = storage_demo.LocalBucket(self.root / "st", "b")
        bucket.create()
        obj = bucket.upload(src, "lab9/test.txt")
        self.assertTrue(obj.is_file())
        dst = bucket.download("lab9/test.txt", self.root / "out.txt")
        self.assertEqual(storage_demo.sha256_of(src), storage_demo.sha256_of(dst))
        self.assertEqual(bucket.list_objects(), [("lab9/test.txt", 5)])

    def test_missing_source(self):
        bucket = storage_demo.LocalBucket(self.root, "b")
        with self.assertRaises(storage_demo.StorageError):
            bucket.upload(self.root / "nope.txt", "k")

    def test_missing_object_and_bad_key(self):
        bucket = storage_demo.LocalBucket(self.root, "b")
        bucket.create()
        with self.assertRaises(storage_demo.StorageError):
            bucket.download("nope", self.root / "x")
        with self.assertRaises(storage_demo.StorageError):
            bucket.download("../escape", self.root / "x")

    def test_env_priority_and_parsing(self):
        env = self.root / ".env"
        env.write_text('# c\nT9_A=file\nT9_B="quoted"\n', encoding="utf-8")
        os.environ["T9_A"] = "system"
        os.environ.pop("T9_B", None)
        self.addCleanup(os.environ.pop, "T9_A", None)
        self.addCleanup(os.environ.pop, "T9_B", None)
        storage_demo.load_env_file(env)
        self.assertEqual(os.environ["T9_A"], "system")
        self.assertEqual(os.environ["T9_B"], "quoted")

    def test_missing_config(self):
        saved = {k: os.environ.pop(k, None) for k in storage_demo.REQUIRED_VARS}
        try:
            with self.assertRaises(storage_demo.StorageError):
                storage_demo.load_config()
        finally:
            for k, v in saved.items():
                if v is not None:
                    os.environ[k] = v


class CliTests(unittest.TestCase):
    def run_cli(self, storage_root):
        env = dict(os.environ, STORAGE_BUCKET="student-bucket", STORAGE_ROOT=storage_root, APP_ENV="test")
        return subprocess.run([sys.executable, str(ROOT / "app" / "storage_demo.py")],
                              capture_output=True, text=True, env=env)

    def test_full_run_twice(self):
        with tempfile.TemporaryDirectory() as tmp:
            for _ in range(2):  # повторный запуск
                result = self.run_cli(tmp)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("Content verification: PASS", result.stdout)
                self.assertIn("- lab9/test.txt (", result.stdout)
            self.assertTrue((Path(tmp) / "student-bucket" / "lab9" / "test.txt").is_file())

    def test_missing_source_file(self):
        src = ROOT / "uploads" / "test.txt"
        backup = src.read_bytes()
        src.unlink()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                result = self.run_cli(tmp)
        finally:
            src.write_bytes(backup)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Исходный файл не найден", result.stderr)


class GitIgnoreTests(unittest.TestCase):
    def check(self, path):
        return subprocess.run(["git", "check-ignore", "-q", path], cwd=ROOT).returncode

    def test_ignore_rules(self):
        self.assertEqual(self.check(".env"), 0)
        self.assertEqual(self.check("storage/x"), 0)
        self.assertEqual(self.check("uploads/downloaded_test.txt"), 0)
        self.assertEqual(self.check(".env.example"), 1)


if __name__ == "__main__":
    unittest.main()
