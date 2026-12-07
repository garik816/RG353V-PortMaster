import hashlib
import runpy
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch


PORT = Path(__file__).resolve().parents[1]
INSTALL = runpy.run_path(str(PORT / "install.py"))["install"]
SCRIPT = b'#!/bin/bash\nexport SDL_TOUCH_MOUSE_EVENTS=0\nenv BOX64_LD_PRELOAD=ftlhelm.so ./box64\n'
LAYOUT = b'''[config]
cursor_speed = 650
swap_ab = 1
rumble = 1
rumble_strength = 0.4

[controls]
a = context_click

[wheel:settings]
kind = settings
down = help "Help"
'''
DEFAULTS = """[config]
layout_version = 7
cursor_speed = 800
swap_buttons = 0
rumble = 1
touch = 0

[controls]
a = mouse_left
"""


class InstallerTest(unittest.TestCase):
    def test_upgrade_backup_and_idempotence(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            launcher = root / "FTL.sh"
            launcher.write_bytes(SCRIPT)
            port = root / "ftl"
            port.mkdir()
            layout = port / "ftlhelm.ini"
            layout.write_bytes(LAYOUT)
            layer = port / "ftlhelm.so"
            layer.write_bytes(b"previous")
            archive = root / "ftlhelm-portmaster.zip"
            with zipfile.ZipFile(archive, "w") as release:
                release.writestr("ftl/ftlhelm.so", b"replacement")
                release.writestr("ftl/ftlhelm.ini", DEFAULTS)

            with self.assertRaises(ValueError):
                INSTALL(launcher, archive)
            self.assertEqual(layer.read_bytes(), b"previous")
            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            with patch.dict(INSTALL.__globals__, ARCHIVE_SHA256=digest):
                backup = INSTALL(launcher, archive)
                self.assertIsNone(INSTALL(launcher, archive))
            self.assertEqual((backup / launcher.name).read_bytes(), SCRIPT)
            self.assertEqual((backup / layout.name).read_bytes(), LAYOUT)
            self.assertEqual((backup / layer.name).read_bytes(), b"previous")
            self.assertEqual(layer.read_bytes(), b"replacement")
            self.assertIn("export SDL_VIDEODRIVER=KMSDRM", launcher.read_text(encoding="utf-8"))
            for line in ("touch = 1", "swap_buttons = 1", "cursor_speed = 650", "a = context_click"):
                self.assertIn(line, layout.read_text(encoding="utf-8").splitlines())
