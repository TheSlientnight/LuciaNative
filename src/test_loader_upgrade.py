"""Upgrade tests use a stand-in for the old library, never a live installation."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import unittest
from unittest.mock import patch

import deploy
import exporter

OLD = b"unexecuted test fixture for Beta 2"
DIGEST = hashlib.sha256(OLD).hexdigest()


class LoaderUpgradeTests(unittest.TestCase):
    def setUp(self):
        home = TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.root = Path(home.name).resolve() / 'Vodka 测试'
        self.mods = self.root / 'mods'
        self.mods.mkdir(parents=True)
        self.dll = self.mods / exporter.DLL
        self.backup = self.root / '.LuciaNative-loader-backup' / 'vicerpf_mods.beta.2.bak'
        self.history = self.root / deploy._HISTORY
        self.enterContext(patch.object(deploy, 'PREVIOUS_LOADER', DIGEST))
        self.enterContext(patch.object(deploy, 'INSTALLED_LOADERS', frozenset((DIGEST, exporter.LOADER))))

    def test_upgrade_preserves_appearance_and_history(self):
        self.dll.write_bytes(OLD)
        record = self.history / '00000001' / 'record.json'
        other = self.mods / 'loose' / exporter.NAME / 'patch' / 'sample'
        for p in (record, other):
            p.parent.mkdir(parents=True)
            p.write_bytes(b'unchanged')
        self.assertEqual(deploy.loader_status(self.root), 'previous')
        self.assertFalse(self.backup.exists())
        deploy.upgrade_loader(self.root)
        self.assertEqual(deploy.loader_status(self.root), 'current')
        self.assertEqual(exporter.checksum(self.dll), exporter.LOADER)
        self.assertEqual(self.backup.read_bytes(), OLD)
        self.assertEqual(list(self.history.iterdir()), [record.parent])
        for p in (record, other):
            self.assertEqual(p.read_bytes(), b'unchanged')
        self.assertEqual(sorted(p.name for p in self.mods.iterdir()), ['loose', exporter.DLL])

    def test_no_loader_no_writes(self):
        self.assertEqual(deploy.loader_status(self.root), 'absent')
        with self.assertRaises(ValueError):
            deploy.upgrade_loader(self.root)
        self.assertEqual(list(self.root.iterdir()), [self.mods])
        self.assertFalse(self.dll.exists())

    def test_repeated_upgrade_preserves_existing_backup(self):
        self.dll.write_bytes(OLD)
        deploy.upgrade_loader(self.root)
        stamp = self.dll.stat().st_mtime_ns
        deploy.upgrade_loader(self.root)
        self.assertEqual(self.dll.stat().st_mtime_ns, stamp)
        self.dll.write_bytes(OLD)
        deploy.upgrade_loader(self.root)
        self.assertEqual(self.backup.read_bytes(), OLD)
        self.assertEqual(list(self.backup.parent.iterdir()), [self.backup])

    def test_existing_tequila_loader_is_recognised_and_never_downgraded(self):
        self.assertIn(exporter.TEQUILA_T2, exporter.INSTALLED_LOADERS)
        self.assertNotEqual(exporter.TEQUILA_T2, exporter.LOADER)
        payload = b'unexecuted T2 fixture'
        digest = hashlib.sha256(payload).hexdigest()
        self.dll.write_bytes(payload)
        with patch.object(deploy, 'TEQUILA_T2', digest), patch.object(
                deploy, 'INSTALLED_LOADERS', frozenset((digest, exporter.LOADER, DIGEST))):
            self.assertEqual(deploy.loader_status(self.root), 'tequila_t2')
            deploy.upgrade_loader(self.root)
            self.assertEqual(self.dll.read_bytes(), payload)
            self.assertEqual(list(self.root.iterdir()), [self.mods])

    def test_foreign_build_rejected(self):
        self.dll.write_bytes(b'unknown')
        for op in (deploy.loader_status, deploy.upgrade_loader):
            with self.assertRaises(ValueError):
                op(self.root)
        self.assertEqual(self.dll.read_bytes(), b'unknown')
        self.assertFalse(self.backup.parent.exists())

    def test_foreign_backup_preserved(self):
        self.dll.write_bytes(OLD)
        self.backup.parent.mkdir()
        self.backup.write_bytes(b'other')
        with self.assertRaises(ValueError):
            deploy.upgrade_loader(self.root)
        self.assertEqual(self.dll.read_bytes(), OLD)
        self.assertEqual(self.backup.read_bytes(), b'other')

    def test_locked_file_leaves_original_and_allows_retry(self):
        self.dll.write_bytes(OLD)
        with patch.object(deploy.os, 'replace', side_effect=PermissionError('busy')):
            with self.assertRaises(ValueError):
                deploy.upgrade_loader(self.root)
        self.assertEqual(self.dll.read_bytes(), OLD)
        self.assertFalse(self.history.exists())
        self.assertEqual(list(self.backup.parent.iterdir()), [self.backup])
        deploy.upgrade_loader(self.root)
        self.assertEqual(deploy.loader_status(self.root), 'current')

    def test_editor_busy_prevents_concurrent_change(self):
        self.dll.write_bytes(OLD)
        (self.history / '.busy').mkdir(parents=True)
        with self.assertRaises(ValueError):
            deploy.upgrade_loader(self.root)
        self.assertEqual(self.dll.read_bytes(), OLD)
        self.assertFalse(self.backup.exists())

    def test_wrong_bundled_file_refused(self):
        self.dll.write_bytes(OLD)
        with patch.object(deploy, 'sources', return_value=self.mods):
            with self.assertRaises(ValueError):
                deploy.upgrade_loader(self.root)
        self.assertEqual(self.dll.read_bytes(), OLD)
        self.assertFalse(self.backup.exists())


if __name__ == '__main__':
    unittest.main()
