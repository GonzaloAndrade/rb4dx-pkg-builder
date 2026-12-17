"""Exercise bundle ingestion without game data, console access, or external tools."""
from pathlib import Path
import tempfile
import unittest
import zipfile
from rb4builder.inputs import inspect_bundle, stage_assets


class BundleInputTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def archive(self, extra=(), prefix='Deluxe-GoldHEN/RB4DX/'):
        path = self.root / 'Deluxe.zip'
        with zipfile.ZipFile(path, 'w') as archive:
            archive.writestr(prefix + 'ps4/config/rb_config.dta_dta_ps4', b'configuration')
            archive.writestr(prefix + 'ps4/dx/overshell/menu.dta_dta_ps4', b'menu')
            for name, content in extra:
                archive.writestr(name, content)
        return path

    def test_nested_bundle_selects_only_assets_and_records_their_bytes(self):
        archive = self.archive([('Deluxe-GoldHEN/README.txt', b'outside assets')])
        destination = self.root / 'assets'
        manifest, report = stage_assets(archive, destination)
        self.assertEqual(len(manifest), 2)  # No fixed 692-file requirement.
        self.assertEqual(report['asset_count'], 2)
        self.assertEqual((destination / 'ps4/dx/overshell/menu.dta_dta_ps4').read_bytes(), b'menu')
        self.assertFalse((destination / 'README.txt').exists())
        self.assertFalse(report['reference_assets_match'])

    def test_zip_traversal_rejected_before_writing_any_assets(self):
        archive = self.archive([('../escaped.txt', b'bad')])
        destination = self.root / 'assets'
        with self.assertRaises(ValueError):
            stage_assets(archive, destination)
        self.assertFalse(destination.exists())
        self.assertFalse((self.root.parent / 'escaped.txt').exists())

    def test_windows_case_collisions_are_rejected(self):
        archive = self.archive([('Deluxe-GoldHEN/RB4DX/ps4/dx/TEXTURE.png', b'a'),
                                ('Deluxe-GoldHEN/RB4DX/ps4/dx/texture.png', b'b')])
        with self.assertRaisesRegex(ValueError, 'duplicadas'):
            inspect_bundle(archive)

    def test_different_plugin_is_not_silently_replaced_by_pinned_source(self):
        archive = self.archive([('Deluxe-GoldHEN/plugins/RB4DX-Plugin.prx', b'other revision')])
        with self.assertRaisesRegex(ValueError, 'otro RB4DX-Plugin'):
            inspect_bundle(archive)

    def test_existing_staging_cannot_mix_assets_from_two_versions(self):
        archive = self.archive()
        destination = self.root / 'assets'
        destination.mkdir()
        (destination / 'old-only.txt').write_text('old')
        with self.assertRaisesRegex(ValueError, 'vacío'):
            stage_assets(archive, destination)
        self.assertEqual((destination / 'old-only.txt').read_text(), 'old')

    def test_two_complete_rb4dx_roots_require_selecting_one(self):
        archive = self.archive([('Second/RB4DX/ps4/config/rb_config.dta_dta_ps4', b'config2')])
        with self.assertRaisesRegex(ValueError, 'única carpeta'):
            inspect_bundle(archive)


if __name__ == '__main__':
    unittest.main()
