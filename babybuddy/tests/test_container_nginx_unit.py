"""Persistent site migration contracts using isolated temporary files."""

import tempfile
import unittest
from pathlib import Path
from babybuddy.container_nginx import configure_nginx


class NginxConfigTests(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        self.root = Path(fixture.name)
        self.templates = self.root / "templates"
        self.templates.mkdir()
        (self.templates / "default.conf").write_text("new site\n")
        (self.templates / "legacy-default.conf").write_text("legacy site\n")
        self.config = self.root / "config"
        self.site = self.config / "nginx/site-confs/default.conf"

    def test_new_install_and_repeated_initialization(self):
        configure_nginx(self.config, self.templates)
        self.assertEqual(self.site.read_text(), "new site\n")
        before = self.site.stat().st_mtime_ns
        configure_nginx(self.config, self.templates)
        self.assertEqual(self.site.stat().st_mtime_ns, before)
        self.assertTrue((self.config / "nginx/tmp/client").is_dir())

    def test_stock_legacy_migration_preserves_backup(self):
        self.site.parent.mkdir(parents=True)
        self.site.write_text("legacy site\n")
        configure_nginx(self.config, self.templates)
        backup = self.site.with_suffix(".conf.pre-1.0.4")
        self.assertEqual(backup.read_text(), "legacy site\n")
        backup.write_text("original backup")
        self.site.write_text("legacy site\n")
        configure_nginx(self.config, self.templates)
        self.assertEqual(backup.read_text(), "original backup")

    def test_custom_site_is_never_overwritten(self):
        self.site.parent.mkdir(parents=True)
        self.site.write_text("custom site")
        with self.assertRaisesRegex(RuntimeError, "requires migration"):
            configure_nginx(self.config, self.templates)
        self.assertEqual(self.site.read_text(), "custom site")
