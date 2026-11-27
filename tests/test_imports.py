"""Importing the modules must not open a browser or touch the network."""

import importlib
import sys


def test_import_has_no_side_effects(monkeypatch):
    import selenium.webdriver

    def boom(*args, **kwargs):
        raise AssertionError("Firefox started at import time")

    monkeypatch.setattr(selenium.webdriver, "Firefox", boom)
    for name in ("data_scrape", "event_creator", "quickstart", "parsing"):
        sys.modules.pop(name, None)
        importlib.import_module(name)


def test_missing_settings_are_listed_together(monkeypatch, tmp_path):
    import event_creator

    for name in event_creator.REQUIRED_SETTINGS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("uni_username", "someone")
    monkeypatch.setattr(event_creator, "PROJECT_DIR", tmp_path)
    try:
        event_creator.load_settings()
    except event_creator.ConfigError as error:
        assert str(error) == "Missing from .env: uni_ID, uni_password, myCalendar_ID"
    else:
        raise AssertionError("ConfigError not raised")
