"""Verified local banks in the same order and coordinates as the atlas."""
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import BadZipFile, ZipFile
from zlib import crc32
import os

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "assets/ssprint.dat"
MAGIC = b"SSDATA01"
# Filename, size and CRC32 of each supported parent bank.
CHIPS = (
    ("136042-101.7a", 65536, 0x6D015C72),
    ("136042-102.7b", 32768, 0x54E21F0A),
    ("136042-103.7c", 32768, 0x64D473A8),
    ("136042-104.7de", 65536, 0x339644ED),
    ("136042-105.6a", 65536, 0x911499FE),
    ("136042-106.6b", 32768, 0xA39B25ED),
    ("136042-107.6c", 65536, 0xB7DED658),
    ("136042-108.6de", 32768, 0x4A804A4C),
    ("136042-109.6fh", 32768, 0x3A051F36),
    ("136042-110.6jh", 32768, 0x9E91E734),
    ("136042-112.6k", 32768, 0xABCBC114),
    ("136042-113.6l", 32768, 0xF869B0FC),
    ("136042-114.6m", 32768, 0x35E70A8D),
    ("136042-115.6n", 32768, 0xFB5677D9),
    ("136042-116.6pr", 32768, 0x1DCDD5AA),
    ("136042-117.6rs", 32768, 0xB15C1B90),
    ("136042-118.6t", 16384, 0x8489D113),
    ("136042-122.6s", 32768, 0x0381F362),
    ("136042-123.6r", 32768, 0xAFF23B5A),
    ("136042-126.6l", 32768, 0x92F5392C),
    ("136042-127.6k", 32768, 0xDE6C4DB9),
    ("136042-325.6n", 32768, 0xAECAA2BF),
    ("136042-329.6f", 32768, 0xED1D6205),
    ("136042-330.7l", 16384, 0xEE312027),
    ("136042-331.7n", 16384, 0x2EF15354),
    ("136042-419.2bc", 16384, 0xB277915A),
    ("136042-420.2d", 16384, 0x170B2C53),
)
SEED_SIZE = 0x1FE - 0x186
DATA_SIZE = sum(size for _, size, _ in CHIPS)


class DataError(ValueError):
    pass


def source_path(root=ROOT):
    choices = (root / "assets/ssprint.dat", root / "assets/ssprint.zip", root / "ssprint.zip")
    return next((p for p in choices if p.is_file()), choices[1])


def check(name, data, size, crc):
    if len(data) != size or crc32(data) != crc:
        raise DataError(f"{name} is damaged or from a different revision.")


def read_archive(path):
    chips = {}
    seed = None
    try:
        with ZipFile(path) as archive:
            for name, size, crc in CHIPS:
                info = archive.getinfo(name)
                if info.file_size != size:
                    raise DataError(f"Unexpected size for {name}.")
                data = archive.read(info)
                check(name, data, size, crc)
                chips[int(name[7:10])] = data
            name = "ssprint-eeprom.bin"
            if name in archive.namelist() and archive.getinfo(name).file_size == 512:
                seed = archive.read(name)[0x186:0x1FE]
    except (KeyError, BadZipFile, RuntimeError, OSError) as exc:
        raise DataError(f"Cannot import {path}: {exc}. Use the complete ssprint parent ZIP.") from exc
    return chips, seed


def read_cache(path):
    # Header, fixed-size banks, optional factory score seed, trailing CRC.
    size = len(MAGIC) + DATA_SIZE + 4
    if path.stat().st_size not in (size, size + SEED_SIZE):
        raise DataError("Unexpected data length.")
    payload = path.read_bytes()
    if not payload.startswith(MAGIC) or crc32(payload[:-4]) != int.from_bytes(payload[-4:], "little"):
        raise DataError("File format or checksum mismatch.")
    chips = {}
    pos = len(MAGIC)
    for name, length, crc in CHIPS:
        data = payload[pos:pos + length]
        check(name, data, length, crc)
        chips[int(name[7:10])] = data
        pos += length
    return chips, payload[pos:-4] or None


def import_archive(path, destination=CACHE):
    chips, seed = read_archive(Path(path))
    payload = MAGIC + b"".join(chips.values()) + (seed or b"")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(dir=destination.parent, suffix=".tmp", delete=False) as file:
            temporary = Path(file.name)
            file.write(payload)
            file.write(crc32(payload).to_bytes(4, "little"))
        if read_cache(temporary) != (chips, seed):
            raise DataError("Local data verification failed.")
        os.replace(temporary, destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    print(f"Verified {len(chips)} banks and saved {destination}. The ZIP can now be moved.")
    return chips, seed


def load_data(path=None):
    path = Path(path) if path is not None else source_path()
    if path.suffix.lower() == ".dat":
        try:
            return read_cache(path)
        except (OSError, DataError) as exc:
            raise DataError(f"Cannot load {path}: {exc} Run python import_data.py with your original ZIP.") from exc
    if not path.is_file():
        raise DataError(f"Missing {path}. Place ssprint.zip in assets for the first run.")
    try:
        return import_archive(path)
    except OSError as exc:
        raise DataError(f"Cannot write {CACHE}. Check permissions and free space. {exc}") from exc
