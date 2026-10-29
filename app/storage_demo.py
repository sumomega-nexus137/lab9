"""Локальная симуляция объектного хранилища (лабораторная работа № 9).

Используется только стандартная библиотека Python. Реального подключения
к облаку (AWS S3 и т.п.) не выполняется: bucket — это каталог на диске.
"""

import hashlib
import os
import shutil
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OBJECT_KEY = "lab9/test.txt"
SOURCE_FILE = PROJECT_ROOT / "uploads" / "test.txt"
DOWNLOADED_FILE = PROJECT_ROOT / "uploads" / "downloaded_test.txt"

REQUIRED_VARS = ("STORAGE_BUCKET", "STORAGE_ROOT", "APP_ENV")
OPTIONAL_VARS = ("STORAGE_ENDPOINT", "STORAGE_ACCESS_KEY", "STORAGE_SECRET_KEY", "STORAGE_REGION")


class StorageError(Exception):
    """Ошибка работы с хранилищем с понятным сообщением для пользователя."""


def load_env_file(path):
    """Читает .env; уже заданные переменные окружения имеют приоритет."""
    path = Path(path)
    if not path.is_file():
        return
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise StorageError(f"Не удалось прочитать файл конфигурации {path}: {exc}") from exc
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        name = name.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        os.environ.setdefault(name, value)


def load_config():
    """Собирает конфигурацию из окружения (после загрузки .env)."""
    config = {name: os.environ.get(name, "").strip() for name in REQUIRED_VARS + OPTIONAL_VARS}
    missing = [name for name in REQUIRED_VARS if not config[name]]
    if missing:
        raise StorageError(
            "Отсутствует обязательная конфигурация: " + ", ".join(missing)
            + ". Задайте переменные окружения или создайте .env по образцу .env.example."
        )
    return config


class LocalBucket:
    """Bucket как каталог <STORAGE_ROOT>/<STORAGE_BUCKET>."""

    def __init__(self, root, name):
        root = Path(root)
        if not root.is_absolute():
            root = PROJECT_ROOT / root
        self.name = name
        self.path = root / name

    def create(self):
        try:
            self.path.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise StorageError(f"Не удалось создать каталог bucket {self.path}: {exc}") from exc

    def _object_path(self, key):
        target = (self.path / key).resolve()
        if self.path.resolve() not in target.parents:
            raise StorageError(f"Недопустимый ключ объекта: {key}")
        return target

    def upload(self, source, key):
        source = Path(source)
        if not source.is_file():
            raise StorageError(f"Исходный файл не найден: {source}")
        target = self._object_path(key)
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise StorageError(f"Не удалось создать каталог {target.parent}: {exc}") from exc
        try:
            shutil.copyfile(source, target)
        except OSError as exc:
            raise StorageError(f"Не удалось прочитать или записать файл ({source} -> {target}): {exc}") from exc
        return target

    def download(self, key, destination):
        source = self._object_path(key)
        if not source.is_file():
            raise StorageError(f"Объект не найден в bucket '{self.name}': {key}")
        destination = Path(destination)
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
        except OSError as exc:
            raise StorageError(f"Не удалось получить объект {key} в {destination}: {exc}") from exc
        return destination

    def list_objects(self):
        """Возвращает [(ключ, размер в байтах)], размер берётся с диска."""
        if not self.path.is_dir():
            return []
        items = []
        for file in sorted(p for p in self.path.rglob("*") if p.is_file()):
            items.append((file.relative_to(self.path).as_posix(), file.stat().st_size))
        return items


def sha256_of(path):
    digest = hashlib.sha256()
    try:
        with open(path, "rb") as handle:
            for chunk in iter(lambda: handle.read(65536), b""):
                digest.update(chunk)
    except OSError as exc:
        raise StorageError(f"Не удалось прочитать файл {path}: {exc}") from exc
    return digest.hexdigest()


def run():
    load_env_file(PROJECT_ROOT / ".env")
    config = load_config()
    print(f"Environment: {config['APP_ENV']}")
    print("Mode: local simulation (no real cloud connection)")

    bucket = LocalBucket(config["STORAGE_ROOT"], config["STORAGE_BUCKET"])
    bucket.create()
    print(f"Bucket ready: {bucket.name} ({bucket.path})")

    target = bucket.upload(SOURCE_FILE, OBJECT_KEY)
    print(f"Upload successful: {SOURCE_FILE.relative_to(PROJECT_ROOT).as_posix()} -> {bucket.name}/{OBJECT_KEY}")

    bucket.download(OBJECT_KEY, DOWNLOADED_FILE)
    print(f"Download successful: {bucket.name}/{OBJECT_KEY} -> {DOWNLOADED_FILE.relative_to(PROJECT_ROOT).as_posix()}")

    source_hash = sha256_of(SOURCE_FILE)
    downloaded_hash = sha256_of(DOWNLOADED_FILE)
    print(f"Source SHA-256:     {source_hash}")
    print(f"Downloaded SHA-256: {downloaded_hash}")
    if source_hash != downloaded_hash:
        raise StorageError("Content verification: FAIL — исходный и скачанный файлы различаются.")
    print("Content verification: PASS")

    print("Objects in bucket:")
    for key, size in bucket.list_objects():
        print(f"- {key} ({size} bytes)")


def main():
    try:
        run()
    except StorageError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
