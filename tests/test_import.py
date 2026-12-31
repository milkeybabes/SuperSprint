"""Exercise first launch, ZIP-free restarts and a failed repair in isolation."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from unittest.mock import patch
import sys

from local_data import CHIPS, DataError, import_archive, load_data, source_path

banks, seed = load_data(Path(sys.argv[1]))
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    assets = root / "assets"
    assets.mkdir()
    data = assets / "ssprint.dat"
    scores = assets / "scores.bin"
    scores.write_bytes(b"local records")
    archive = root / "ssprint.zip"
    with ZipFile(archive, "w") as z:
        for name, _, _ in CHIPS:
            z.writestr(name, banks[int(name[7:10])])
        z.writestr("clone/136042-101.7a", b"ignored")
        if seed:
            z.writestr("ssprint-eeprom.bin", bytes(0x186) + seed + bytes(2))
    assert source_path(root) == archive
    import_archive(archive, data)
    assert source_path(root) == data
    archive.unlink()
    with patch("local_data.ZipFile", side_effect=AssertionError("ZIP reopened")):
        assert load_data(data) == (banks, seed)
    good = data.read_bytes()
    with ZipFile(archive, "w") as z:
        z.writestr(CHIPS[0][0], bytes(CHIPS[0][1]))
    try:
        import_archive(archive, data)
    except DataError:
        pass
    else:
        raise AssertionError("An invalid replacement was accepted")
    assert data.read_bytes() == good and scores.read_bytes() == b"local records"
    data.write_bytes(good[:-1] + bytes([good[-1] ^ 1]))
    try:
        load_data(data)
    except DataError as exc:
        assert "import_data.py" in str(exc)
    else:
        raise AssertionError("A corrupt bank file was accepted")
    assert not list(assets.glob("*.tmp"))
print("Verified import, offline restart, score preservation and corruption detection.")
