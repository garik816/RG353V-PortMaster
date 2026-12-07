import re
import runpy
import tempfile
import unittest
from pathlib import Path


PORT = Path(__file__).resolve().parents[1]
MODULE = runpy.run_path(str(PORT / "install.py"))
ORIGINAL = b"#!/bin/bash\n" + MODULE["LAUNCH"].encode() + b'\n$ESUDO umount "$godot_dir"\n'


class InstallerTest(unittest.TestCase):
    def test_install_and_refresh_existing_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "cassettebeasts").mkdir()
            launcher = root / "Cassette Beasts.sh"
            launcher.write_bytes(ORIGINAL)
            install = MODULE["install"]
            backup = install(launcher)
            self.assertEqual(backup.read_bytes(), ORIGINAL)
            patched = launcher.read_text(encoding="utf-8")
            self.assertIsNone(install(launcher))
            old = re.sub(r"(?m)^ *echo '.*Mali g2p0", "      echo 'Mali v1: Mali g2p0", patched)
            launcher.write_bytes(old.encode())
            self.assertIsNotNone(install(launcher))
            self.assertEqual(launcher.read_text(encoding="utf-8"), patched)

    def test_unknown_launcher_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            launcher = Path(directory) / "Cassette Beasts.sh"
            launcher.write_bytes(b"#!/bin/bash\nexit 0\n")
            with self.assertRaises(ValueError):
                MODULE["install"](launcher)
            self.assertEqual(launcher.read_bytes(), b"#!/bin/bash\nexit 0\n")
