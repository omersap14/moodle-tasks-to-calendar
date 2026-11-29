"""Moodle side: start Firefox, log in, and read the Assignment cards from the dashboard."""

from __future__ import annotations

import logging
from pathlib import Path

from bs4 import BeautifulSoup, Tag
from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.firefox.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

log = logging.getLogger(__name__)

DASHBOARD_URL = "https://moodle.tau.ac.il/my/"
LOGIN_URL = "https://moodle.tau.ac.il/login/index.php"


class MoodleError(RuntimeError):
    """Moodle could not be reached, logged in to, or read."""


def get_cached_geckodriver() -> str | None:
    """Return the newest geckodriver Selenium downloaded before, or None."""
    cache_dir = Path.home() / ".cache" / "selenium" / "geckodriver"
    drivers = list(cache_dir.rglob("geckodriver.exe"))
    if not drivers:
        return None
    return str(max(drivers, key=lambda path: path.stat().st_mtime))


def make_driver(headless: bool) -> WebDriver:
    """Start Firefox. Falls back to the cached geckodriver when offline."""
    options = Options()
    if headless:
        options.add_argument("--headless")
    try:
        return webdriver.Firefox(options=options)
    except WebDriverException as error:
        cached = get_cached_geckodriver()
        if not cached:
            raise
        log.warning("Could not get geckodriver online (%s). Using cached %s", error.msg, cached)
        return webdriver.Firefox(service=Service(executable_path=cached), options=options)


def login(driver: WebDriver, username: str, student_id: str, password: str) -> None:
    """Log in to TAU Moodle. Raises MoodleError if the dashboard doesn't appear."""
    driver.get(DASHBOARD_URL)
    WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.XPATH, f"//a[@href='{LOGIN_URL}']"))
    ).click()

    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, "Ecom_User_ID")))
    driver.find_element(By.ID, "Ecom_User_ID").send_keys(username)
    driver.find_element(By.ID, "Ecom_User_Pid").send_keys(student_id)
    driver.find_element(By.ID, "Ecom_Password").send_keys(password)
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, "loginButton"))).click()

    log.info("Login submitted, waiting for Moodle")
    try:
        # The user menu only exists for a logged-in user.
        WebDriverWait(driver, 20).until(EC.presence_of_element_located((By.ID, "user-menu-toggle")))
    except TimeoutException as error:
        raise MoodleError("Moodle login failed: check the values in .env") from error
    log.info("Logged in to Moodle")


def get_tasks(driver: WebDriver) -> list[Tag]:
    """Return the Assignment cards on the dashboard. An empty list means no Assignments."""
    try:
        WebDriverWait(driver, 20).until(EC.presence_of_element_located((By.ID, "page-header")))
    except TimeoutException as error:
        raise MoodleError("Moodle dashboard did not load") from error
    try:
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "action_div")))
    except TimeoutException:
        log.info("Dashboard loaded with no Assignments")
        return []

    page = BeautifulSoup(driver.page_source, features="html.parser")
    # One <div id="action_div"> per Assignment card on the dashboard timeline.
    cards = page.find_all("div", id="action_div")
    log.info("Found %d Assignment cards", len(cards))
    return list(cards)
