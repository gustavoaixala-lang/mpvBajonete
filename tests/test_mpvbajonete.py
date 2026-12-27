import importlib.machinery
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


PROJECT_ROOT = Path(__file__).resolve().parents[1]
APP_PATH = PROJECT_ROOT / "mpvbajonete_1.0.3_all" / "usr" / "bin" / "mpvBajonete"
sys.dont_write_bytecode = True
SPEC = importlib.util.spec_from_loader(
    "mpvBajonete", importlib.machinery.SourceFileLoader("mpvBajonete", str(APP_PATH))
)
APP = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(APP)
PLAYLIST_URL = "https://www.youtube.com/playlist?list=PL1234567890"


def build_test_entry(name="Mi playlist"):
    return APP.build_launcher_entry(name, PLAYLIST_URL, "shuffle_once", False, False)


def create_launcher_files(root, entry=None, legacy=False):
    entry = entry or build_test_entry()
    root = Path(root)
    bin_dir = root / "bin"
    desktop_dir = root / "desktop"
    artifacts = APP.build_artifacts(
        entry["name"],
        entry["url"],
        entry["video"],
        entry["subtitles"],
        entry["mode"],
        bin_dir=bin_dir,
        desktop_dir=desktop_dir,
    )
    if legacy:
        player_path = bin_dir / f"{entry['slug']}-mpv.py"
        player_content, player_mode = artifacts[player_path]
        artifacts[player_path] = (
            player_content.replace(
                b'new_from_icon_name("mpvBajonete")',
                b'new_from_icon_name("mpv")',
            ),
            player_mode,
        )
        current_desktop_path = desktop_dir / f"mpvBajonete-{entry['slug']}.desktop"
        desktop_content, desktop_mode = artifacts.pop(current_desktop_path)
        desktop_content = desktop_content.replace(
            f"Name=mpvBajonete - {entry['name']}\n".encode("utf-8"),
            f"Name={entry['name']}\n".encode("utf-8"),
        )
        artifacts[desktop_dir / f"{entry['slug']}.desktop"] = (
            desktop_content,
            desktop_mode,
        )
    APP.write_artifacts(artifacts)
    return entry, bin_dir, desktop_dir


def catalog_record(entry, bin_dir, desktop_dir):
    return {
        **entry,
        "bin_dir": str(bin_dir),
        "desktop_dir": str(desktop_dir),
    }


def write_catalog(catalog_path, launchers, schema_version=2):
    catalog_path.write_text(
        json.dumps({"schema_version": schema_version, "launchers": launchers}),
        encoding="utf-8",
    )


class ArtifactNamingTests(unittest.TestCase):
    def test_generated_player_and_desktop_use_expected_icon_and_prefix(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            artifacts = APP.build_artifacts(
                "Mi playlist",
                "https://www.youtube.com/playlist?list=PL1234567890",
                False,
                False,
                "shuffle_once",
                bin_dir=root / "bin",
                desktop_dir=root / "desktop",
            )

            player_path = root / "bin" / "mi-playlist-mpv.py"
            desktop_path = root / "desktop" / "mpvBajonete-mi-playlist.desktop"
            self.assertIn(player_path, artifacts)
            self.assertIn(desktop_path, artifacts)
            self.assertIn(
                'Gtk.StatusIcon.new_from_icon_name("mpvBajonete")',
                artifacts[player_path][0].decode("utf-8"),
            )
            self.assertIn(
                "Name=mpvBajonete - Mi playlist\n",
                artifacts[desktop_path][0].decode("utf-8"),
            )
            self.assertIn(
                "Icon=mpvBajonete\n",
                artifacts[desktop_path][0].decode("utf-8"),
            )


class SettingsTests(unittest.TestCase):
    def test_missing_settings_use_provided_default_directories(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            defaults = {
                "bin_dir": root / "home" / ".local" / "bin",
                "desktop_dir": root / "home" / "Desktop",
            }

            settings = APP.load_settings(
                root / "config" / "settings.json", **defaults
            )

            self.assertEqual(settings, defaults)


class CatalogManagementTests(unittest.TestCase):
    def test_registration_records_custom_artifact_locations(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            entry = build_test_entry()
            bin_dir = root / "custom-bin"
            desktop_dir = root / "custom-desktop"
            catalog_path = root / "launchers.json"

            with patch.object(APP, "discover_legacy_launchers", return_value=[]):
                launchers = APP.register_launcher_entry(
                    entry,
                    catalog_path=catalog_path,
                    bin_dir=bin_dir,
                    desktop_dir=desktop_dir,
                )

            self.assertEqual(launchers[0]["bin_dir"], str(bin_dir))
            self.assertEqual(launchers[0]["desktop_dir"], str(desktop_dir))
            self.assertEqual(json.loads(catalog_path.read_text())["schema_version"], 2)

    def test_v1_catalog_migrates_without_losing_entries(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            catalog_path = root / "launchers.json"
            entry = build_test_entry()
            write_catalog(catalog_path, [entry], schema_version=1)

            with patch.object(APP, "discover_legacy_launchers", return_value=[]):
                launchers = APP.load_catalog(
                    catalog_path,
                    bin_dir=root / "scan-bin",
                    desktop_dir=root / "scan-desktop",
                )

            self.assertEqual(len(launchers), 1)
            self.assertEqual(
                {key: launchers[0][key] for key in APP.LAUNCHER_ENTRY_FIELDS}, entry
            )
            self.assertEqual(launchers[0]["bin_dir"], str(APP.OUTPUT_BIN_DIR))
            self.assertEqual(launchers[0]["desktop_dir"], str(APP.OUTPUT_DESKTOP_DIR))
            self.assertEqual(json.loads(catalog_path.read_text())["schema_version"], 2)

    def test_import_recognizes_old_and_prefixed_desktop_files(self):
        for legacy in (True, False):
            with self.subTest(legacy=legacy), tempfile.TemporaryDirectory() as temporary_directory:
                root = Path(temporary_directory)
                entry, bin_dir, desktop_dir = create_launcher_files(
                    root, legacy=legacy
                )

                found = APP.discover_legacy_launchers(
                    bin_dir, desktop_dir, APP.INSTALL_BIN_DIR
                )

                self.assertEqual(len(found), 1)
                self.assertEqual(found[0]["slug"], entry["slug"])
                self.assertEqual(found[0]["bin_dir"], str(bin_dir))
                self.assertEqual(found[0]["desktop_dir"], str(desktop_dir))

    def test_ambiguous_old_and_new_desktops_are_not_touched(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            entry, bin_dir, desktop_dir = create_launcher_files(root, legacy=True)
            new_desktop = APP.build_artifacts(
                entry["name"],
                entry["url"],
                entry["video"],
                entry["subtitles"],
                entry["mode"],
                bin_dir=bin_dir,
                desktop_dir=desktop_dir,
            )
            new_desktop_path = desktop_dir / f"mpvBajonete-{entry['slug']}.desktop"
            APP.write_artifacts({new_desktop_path: new_desktop[new_desktop_path]})
            old_desktop_path = desktop_dir / f"{entry['slug']}.desktop"
            record = catalog_record(entry, bin_dir, desktop_dir)

            with self.assertRaises(ValueError):
                APP.delete_registered_artifacts(record, lambda *_args: True)

            self.assertTrue(old_desktop_path.is_file())
            self.assertTrue(new_desktop_path.is_file())

    def test_regeneration_moves_verified_artifacts_after_catalog_update(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            entry, source_bin, source_desktop = create_launcher_files(root, legacy=True)
            record = catalog_record(entry, source_bin, source_desktop)
            catalog_path = root / "launchers.json"
            write_catalog(catalog_path, [record])
            target_bin = root / "target-bin"
            target_desktop = root / "target-desktop"

            with patch.object(APP, "discover_legacy_launchers", return_value=[]):
                result = APP.regenerate_registered_artifacts(
                    record,
                    lambda *_args: True,
                    bin_dir=target_bin,
                    desktop_dir=target_desktop,
                    catalog_path=catalog_path,
                )

            self.assertIsNotNone(result)
            self.assertFalse((source_bin / f"{entry['slug']}-mpv.py").exists())
            self.assertFalse((source_bin / f"{entry['slug']}-close-to-tray.lua").exists())
            self.assertFalse((source_desktop / f"{entry['slug']}.desktop").exists())
            self.assertTrue((target_desktop / f"mpvBajonete-{entry['slug']}.desktop").is_file())
            with patch.object(APP, "discover_legacy_launchers", return_value=[]):
                migrated = APP.load_catalog(catalog_path)
            self.assertEqual(migrated[0]["bin_dir"], str(target_bin))
            self.assertEqual(migrated[0]["desktop_dir"], str(target_desktop))

    def test_cancelled_or_conflicted_regeneration_preserves_sources(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            entry, source_bin, source_desktop = create_launcher_files(root, legacy=True)
            record = catalog_record(entry, source_bin, source_desktop)
            target_bin = root / "target-bin"
            target_desktop = root / "target-desktop"
            source_player = source_bin / f"{entry['slug']}-mpv.py"
            source_desktop_file = source_desktop / f"{entry['slug']}.desktop"

            canceled = APP.regenerate_registered_artifacts(
                record,
                lambda *_args: False,
                bin_dir=target_bin,
                desktop_dir=target_desktop,
                catalog_path=root / "cancelled-catalog.json",
            )
            self.assertIsNone(canceled)
            self.assertTrue(source_player.is_file())
            self.assertTrue(source_desktop_file.is_file())

            target_desktop.mkdir()
            conflict = target_desktop / f"mpvBajonete-{entry['slug']}.desktop"
            conflict.write_text("unrelated", encoding="utf-8")
            with self.assertRaises(ValueError):
                APP.regenerate_registered_artifacts(
                    record,
                    lambda *_args: self.fail("No se debe confirmar un destino ajeno"),
                    bin_dir=target_bin,
                    desktop_dir=target_desktop,
                    catalog_path=root / "conflicted-catalog.json",
                )
            self.assertTrue(source_player.is_file())
            self.assertTrue(source_desktop_file.is_file())
            self.assertEqual(conflict.read_text(encoding="utf-8"), "unrelated")

    def test_catalog_write_failure_keeps_verified_sources(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            entry, source_bin, source_desktop = create_launcher_files(root, legacy=True)
            record = catalog_record(entry, source_bin, source_desktop)
            source_player = source_bin / f"{entry['slug']}-mpv.py"
            target_bin = root / "target-bin"
            target_desktop = root / "target-desktop"
            catalog_path = root / "catalog-directory"
            catalog_path.mkdir()

            with self.assertRaises(OSError):
                APP.regenerate_registered_artifacts(
                    record,
                    lambda *_args: True,
                    bin_dir=target_bin,
                    desktop_dir=target_desktop,
                    catalog_path=catalog_path,
                )

            self.assertTrue(source_player.is_file())
            self.assertTrue((source_desktop / f"{entry['slug']}.desktop").is_file())
            self.assertTrue((target_desktop / f"mpvBajonete-{entry['slug']}.desktop").is_file())

    def test_deletion_uses_registered_locations(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            entry, source_bin, source_desktop = create_launcher_files(root, legacy=True)
            record = catalog_record(entry, source_bin, source_desktop)

            result = APP.delete_registered_artifacts(record, lambda *_args: True)

            self.assertIsNotNone(result)
            self.assertEqual(list(source_bin.iterdir()), [])
            self.assertEqual(list(source_desktop.iterdir()), [])

    def test_deletion_refuses_unverified_files(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            entry, source_bin, source_desktop = create_launcher_files(root, legacy=True)
            record = catalog_record(entry, source_bin, source_desktop)
            source_player = source_bin / f"{entry['slug']}-mpv.py"
            source_player.write_text("not a generated player", encoding="utf-8")

            with self.assertRaises(ValueError):
                APP.delete_registered_artifacts(record, lambda *_args: True)

            self.assertTrue(source_player.is_file())
            self.assertTrue((source_desktop / f"{entry['slug']}.desktop").is_file())

    def test_deletion_refuses_symlinks_without_touching_the_target(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            entry, source_bin, source_desktop = create_launcher_files(root, legacy=True)
            record = catalog_record(entry, source_bin, source_desktop)
            unrelated = root / "unrelated.txt"
            unrelated.write_text("keep", encoding="utf-8")
            source_player = source_bin / f"{entry['slug']}-mpv.py"
            source_player.unlink()
            source_player.symlink_to(unrelated)

            with self.assertRaises(ValueError):
                APP.delete_registered_artifacts(record, lambda *_args: True)

            self.assertTrue(source_player.is_symlink())
            self.assertEqual(unrelated.read_text(encoding="utf-8"), "keep")

class SettingsPersistenceTests(unittest.TestCase):
    def test_settings_are_persisted_and_loaded(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            settings_path = root / "config" / "settings.json"
            selected = {
                "bin_dir": root / "custom-bin",
                "desktop_dir": root / "custom-desktop",
            }

            APP.save_settings(selected, settings_path)

            self.assertEqual(APP.load_settings(settings_path), selected)

    def test_invalid_settings_fall_back_to_defaults(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            settings_path = root / "settings.json"
            settings_path.write_text('{"bin_dir": "relative"}', encoding="utf-8")
            defaults = {
                "bin_dir": root / "default-bin",
                "desktop_dir": root / "default-desktop",
            }

            settings = APP.load_settings(settings_path, **defaults)

            self.assertEqual(settings, defaults)


if __name__ == "__main__":
    unittest.main()