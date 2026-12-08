import importlib.util
import os
from pathlib import Path
import sys
import unittest


@unittest.skipUnless(sys.platform.startswith('linux'), 'Потрібен Linux evdev')
class TouchPointerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        script = Path(__file__).resolve().parents[1] / 'touch-pointer.py'
        spec = importlib.util.spec_from_file_location('touch_pointer', script)
        cls.pointer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.pointer)

    def translate(self, events):
        pointer = self.pointer
        source, write_source = os.pipe()
        read_output, output = os.pipe()
        try:
            with os.fdopen(write_source, 'wb') as stream:
                for event in events:
                    stream.write(pointer.EVENT.pack(0, 0, *event))
            pointer.forward(source, output, 640, 480, (0, 639), (0, 479))
            return [event[2:] for event in pointer.EVENT.iter_unpack(os.read(read_output, 4096))]
        finally:
            for descriptor in (source, read_output, output):
                os.close(descriptor)

    def test_drag_releases_once_after_a_dropped_frame(self):
        events = self.translate([
            (3, 0, 319), (3, 1, 327), (1, 330, 1), (0, 0, 0),
            (3, 0, 350), (3, 1, 335), (0, 0, 0),
            (0, 3, 0), (1, 330, 1), (0, 0, 0), (1, 330, 0), (0, 0, 0),
        ])
        self.assertEqual(events, [
            (2, 0, -2560), (2, 1, -1920), (0, 0, 0),
            (2, 0, 319), (2, 1, 327), (0, 0, 0),
            (1, 272, 1), (0, 0, 0), (2, 0, 31), (2, 1, 8), (0, 0, 0),
            (1, 272, 0), (0, 0, 0),
        ])
