"""Importing the modules must not open a browser or touch the network."""

import importlib
import sys


def test_import_has_no_side_effects(monkeypatch):
    import selenium.webdriver

    def boom(*args, **kwargs):
        raise AssertionError("Firefox started at import time")

    monkeypatch.setattr(selenium.webdriver, "Firefox", boom)
    for name in ("moodle_login", "main_sync", "google_auth", "parse_to_assignments"):
        sys.modules.pop(name, None)
        importlib.import_module(name)


def test_missing_settings_are_listed_together(monkeypatch, tmp_path):
    import main_sync

    for name in main_sync.REQUIRED_SETTINGS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("uni_username", "someone")
    monkeypatch.setattr(main_sync, "PROJECT_DIR", tmp_path)
    try:
        main_sync.load_settings()
    except main_sync.ConfigError as error:
        assert str(error) == "Missing from .env: uni_ID, uni_password, myCalendar_ID"
    else:
        raise AssertionError("ConfigError not raised")
