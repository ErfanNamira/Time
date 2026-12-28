"""Tests for settings persistence, validation and corruption recovery."""
import json

from time_app.settings import DEFAULT_WARNING_INTERVALS, Settings, SettingsManager


class TestSettingsValidation:
    def test_defaults(self):
        s = Settings()
        assert s.run_on_startup is False
        assert s.minimize_to_tray is True
        assert s.show_notifications is True
        assert s.warn_before_execution is True
        assert s.warning_intervals == (300, 60, 10)
        assert s.clock_format == "24h"
        assert s.theme == "system"
        assert s.remember_last_mode is True
        assert s.remember_last_action is True
        assert s.last_mode is None
        assert s.last_action is None

    def test_from_dict_roundtrip(self):
        s = Settings(run_on_startup=True, clock_format="12h",
                     last_mode="countdown", last_action="shutdown")
        data = s.to_dict()
        assert Settings.from_dict(data) == s

    def test_unknown_keys_dropped(self):
        result = Settings.from_dict({"theme": "dark", "telemetry": "yes"})
        assert result.theme == "dark"
        assert not hasattr(result, "telemetry")

    def test_invalid_theme_falls_back(self):
        assert Settings.from_dict({"theme": "pink"}).theme == "system"

    def test_invalid_clock_format_falls_back(self):
        assert Settings.from_dict({"clock_format": "hex"}).clock_format == "24h"

    def test_non_bool_coerced_to_default(self):
        assert Settings.from_dict({"show_notifications": "yes"}).show_notifications is True

    def test_intervals_normalized(self):
        result = Settings.from_dict({"warning_intervals": [10, 300, 10, 60, 20, 40]})
        # sorted descending, deduplicated, capped at 5 entries
        assert result.warning_intervals == (300, 60, 40, 20, 10)

    def test_intervals_invalid_entries_dropped(self):
        result = Settings.from_dict({"warning_intervals": [300, "x", 60]})
        assert result.warning_intervals == (300, 60)

    def test_intervals_all_invalid_falls_back(self):
        result = Settings.from_dict({"warning_intervals": [0, -5, "a"]})
        assert result.warning_intervals == DEFAULT_WARNING_INTERVALS

    def test_bad_last_values(self):
        result = Settings.from_dict({"last_mode": "nonsense",
                                     "last_action": "reboot"})
        assert result.last_mode is None
        assert result.last_action is None

    def test_non_dict_becomes_defaults(self):
        assert Settings.from_dict("junk") == Settings()  # type: ignore[arg-type]


class TestSettingsManager:
    def test_missing_file_gives_defaults(self, tmp_path):
        manager = SettingsManager(tmp_path)
        assert manager.settings == Settings()

    def test_save_and_reload(self, tmp_path):
        manager = SettingsManager(tmp_path)
        manager.update(theme="dark", clock_format="12h")
        reloaded = SettingsManager(tmp_path)
        assert reloaded.settings.theme == "dark"
        assert reloaded.settings.clock_format == "12h"

    def test_atomic_save_leaves_no_temp_file(self, tmp_path):
        manager = SettingsManager(tmp_path)
        manager.update(run_on_startup=True)
        assert list(tmp_path.iterdir()) == [tmp_path / "settings.json"]

    def test_corrupt_json_recovers_to_defaults(self, tmp_path):
        (tmp_path / "settings.json").write_text("{ this is not json",
                                               encoding="utf-8")
        manager = SettingsManager(tmp_path)
        assert manager.settings == Settings()
        backup = tmp_path / "settings.json.corrupt"
        assert backup.exists()
        assert "not json" in backup.read_text(encoding="utf-8")

    def test_valid_json_with_garbage_fields_recovers(self, tmp_path):
        payload = json.dumps({"theme": 42, "warning_intervals": "many"})
        (tmp_path / "settings.json").write_text(payload, encoding="utf-8")
        manager = SettingsManager(tmp_path)
        assert manager.settings == Settings()

    def test_update_persists_immediately(self, tmp_path):
        manager = SettingsManager(tmp_path)
        manager.update(warning_intervals=(120, 30))
        on_disk = json.loads((tmp_path / "settings.json").read_text("utf-8"))
        assert on_disk["warning_intervals"] == [120, 30]
        assert on_disk["version"] == 1

    def test_replace_persists_object(self, tmp_path):
        manager = SettingsManager(tmp_path)
        manager.replace(Settings(theme="light", last_mode="clock"))
        on_disk = json.loads((tmp_path / "settings.json").read_text("utf-8"))
        assert on_disk["theme"] == "light"
        assert on_disk["last_mode"] == "clock"
