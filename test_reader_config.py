import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import reader_config as c


class ReaderConfigTests(unittest.TestCase):
    def test_native_and_renamed_executable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            native = root / 'pinread.ini'
            legacy = root / 'pinemhi.ini'
            native.write_text('[paths]\nVP=own saves\nupstream=maps\n')
            original = '[paths]\nVP=studio saves/\n[options]\nhiscores=1\n[user]\ncode=%ignored%\n'.encode('utf-16')
            legacy.write_bytes(original)
            self.assertEqual(c.load_paths(root/'PinRead.exe')[1], {'nvram': root/'own saves', 'py-pinmame-nvmaps': root/'maps'})
            self.assertEqual(c.load_paths(root/'PINemHi.exe')[1], {'nvram': root/'studio saves'})
            self.assertEqual(legacy.read_bytes(), original)
            self.assertEqual(c.load_paths(root/'PinRead.exe', legacy)[0], legacy)

    def test_missing_ini(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(c.load_paths(Path(tmp)/'PinRead.exe'), (None, {}))
            with self.assertRaises(FileNotFoundError):
                c.load_paths(Path(tmp)/'PinRead.exe', Path(tmp)/'missing.ini')

    def test_application_path_in_frozen_app(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            with patch.object(c.sys, 'frozen', True, create=True), patch.object(c.sys, 'executable', str(root/'PinRead.exe')):
                self.assertEqual(c.application_path(root/'temp'/'pinread.py'), root/'PinRead.exe')
