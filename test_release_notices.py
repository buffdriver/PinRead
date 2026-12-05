"""Synthetic tests for release notice collection; no Windows binary required."""
from pathlib import Path
import tempfile
import unittest

from release_notices import collect_openssl_notices, inventory_notice


class FakeArchive:
    def __init__(self, files):
        self.files = files
        self.toc = files

    def extract(self, name):
        return self.files[name]


class ReleaseNoticeTests(unittest.TestCase):
    def test_matching_version_copied_once(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / '3.5.9'
            source.mkdir()
            for name in ('LICENSE.txt', 'COPYRIGHT.txt'):
                (source / name).write_text(name, encoding='utf-8')
            dest = root / 'out'
            dest.mkdir()
            archive = FakeArchive({'libcrypto-3.dll': b'OpenSSL 3.5.9 29 Sep 2026\0',
                                   'libssl-3.dll': b'OpenSSL 3.5.9\0',
                                   'other.dll': b'not OpenSSL'})
            result = collect_openssl_notices(archive, dest, root)
            self.assertEqual(len(result), 2)
            self.assertEqual(len(list(dest.iterdir())), 2)
            self.assertEqual((dest / 'OpenSSL-3.5.9-LICENSE.txt').read_text(),
                             'LICENSE.txt')

    def test_unknown_version_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = FakeArchive({'libcrypto-3.dll': b'OpenSSL 3.6.1\0'})
            with self.assertRaisesRegex(RuntimeError, 'lacks reviewed notices'):
                collect_openssl_notices(archive, root, root)

    def test_ambiguous_version_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = FakeArchive({'libcrypto-3.dll': b'OpenSSL 3.5.9\0OpenSSL 3.6.1\0'})
            with self.assertRaisesRegex(RuntimeError, 'Cannot identify'):
                collect_openssl_notices(archive, root, root)

    def test_native_inventory_has_no_upstream_claim(self):
        self.assertIn('native-only build', '\n'.join(inventory_notice(None, 'abc')))
        self.assertNotIn('ODbL', '\n'.join(inventory_notice(None, 'abc')))

    def test_combined_inventory_has_provenance(self):
        info = dict(maps_revision='maps-sha', parser_revision='parser-sha',
                    index_sha256='index-hash')
        notice = '\n'.join(inventory_notice(info, 'source-sha'))
        for term in ('source-sha', 'maps-sha', 'parser-sha', 'index-hash',
                     'ODbL 1.0', 'DbCL 1.0', 'machine-readable'):
            self.assertIn(term, notice)


if __name__ == '__main__':
    unittest.main()
