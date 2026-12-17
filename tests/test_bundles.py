"""Exercise bundle ingestion without game data, console access, or external tools."""
from pathlib import Path
import hashlib
import tempfile
import unittest
from unittest.mock import patch
import zipfile
from rb4builder.common import profile
from rb4builder.inputs import inspect_bundle, resolve_inputs, stage_assets


class BundleInputTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def archive(self, extra=(), prefix='Deluxe-GoldHEN/RB4DX/'):
        path = self.root / 'RB4DX-PS4.zip'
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

    def test_official_goldhen_and_hen_zip_selects_only_goldhen_assets(self):
        plugin = b'reference plugin'
        expected = {**profile(), 'plugin_prx_sha256': hashlib.sha256(plugin).hexdigest()}
        archive = self.archive([
            ('GoldHEN/plugins/RB4DX-Plugin.prx', plugin),
            ('GoldHEN/plugins.ini', b'plugin configuration'),
            ('hen/plugins/RB4DX-Plugin.elf', b'alternative loader'),
            ('hen/plugins.ini', b'alternative configuration'),
        ], prefix='GoldHEN/RB4DX/')
        destination = self.root / 'assets'
        with patch('rb4builder.inputs.profile', return_value=expected):
            manifest, report = stage_assets(archive, destination)
        self.assertEqual(report['prefix'], 'GoldHEN/RB4DX/')
        self.assertEqual(report['plugin_evidence'], 'reference PRX matched')
        self.assertEqual(set(manifest), {'ps4/config/rb_config.dta_dta_ps4',
                                         'ps4/dx/overshell/menu.dta_dta_ps4'})
        self.assertEqual({path.relative_to(destination).as_posix()
                          for path in destination.rglob('*') if path.is_file()}, set(manifest))

    def test_extracted_bundle_and_goldhen_and_rb4dx_folders_are_supported(self):
        archive = self.archive([('hen/plugins.ini', b'alternative configuration')],
                               prefix='GoldHEN/RB4DX/')
        extracted = self.root / 'extracted'
        with zipfile.ZipFile(archive) as bundle:
            bundle.extractall(extracted)
        for source, prefix in ((extracted, 'GoldHEN/RB4DX/'),
                               (extracted / 'GoldHEN', 'RB4DX/'),
                               (extracted / 'GoldHEN/RB4DX', '')):
            with self.subTest(source=source):
                report = inspect_bundle(source)
                self.assertEqual(report['prefix'], prefix)
                self.assertEqual(report['asset_count'], 2)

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


class DefaultInputPathTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.inputs = self.root / 'inputs'
        (self.inputs / 'tools').mkdir(parents=True)
        for name in ('base.pkg', 'update.pkg', 'tools/orbis-pub-cmd.exe'):
            (self.inputs / name).write_bytes(b'input path fixture')
        root_patch = patch('rb4builder.inputs.ROOT', self.root)
        root_patch.start()
        self.addCleanup(root_patch.stop)
        env_patch = patch.dict('os.environ', {'RB4DX_PACKAGER': ''})
        env_patch.start()
        self.addCleanup(env_patch.stop)

    def test_original_download_name_takes_priority_over_legacy_zip_and_folder(self):
        for name in ('RB4DX-PS4.zip', 'Deluxe.zip'):
            (self.inputs / name).write_bytes(b'bundle fixture')
        (self.inputs / 'RB4DX').mkdir()
        values = resolve_inputs()
        self.assertEqual(values['deluxe'], self.inputs / 'RB4DX-PS4.zip')
        self.assertEqual(values['packager'], self.inputs / 'tools/orbis-pub-cmd.exe')

    def test_legacy_zip_and_extracted_folder_remain_supported(self):
        legacy = self.inputs / 'Deluxe.zip'
        legacy.write_bytes(b'bundle fixture')
        folder = self.inputs / 'RB4DX'
        folder.mkdir()
        self.assertEqual(resolve_inputs()['deluxe'], legacy)
        legacy.unlink()
        self.assertEqual(resolve_inputs()['deluxe'], folder)

    def test_explicit_path_overrides_defaults_and_missing_path_does_not_fall_back(self):
        (self.inputs / 'RB4DX-PS4.zip').write_bytes(b'bundle fixture')
        explicit = self.root / 'selected.zip'
        explicit.write_bytes(b'selected bundle')
        self.assertEqual(resolve_inputs(deluxe=explicit)['deluxe'], explicit)
        with self.assertRaises(ValueError):
            resolve_inputs(deluxe=self.root / 'missing.zip')

    def test_missing_bundle_error_uses_the_original_download_filename(self):
        with self.assertRaisesRegex(ValueError, r'RB4DX-PS4\.zip'):
            resolve_inputs()


if __name__ == '__main__':
    unittest.main()
