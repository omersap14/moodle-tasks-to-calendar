import traceback
from pathlib import Path
from selenium.webdriver.firefox.service import Service
from bs4 import BeautifulSoup as soup
from selenium import webdriver
from selenium.common import WebDriverException
from selenium.webdriver.common.by import By
import os
import sys
from dotenv import load_dotenv
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.firefox.options import Options
from selenium.common.exceptions import TimeoutException

def get_cached_geckodriver() -> str | None:
  cache_dir = Path.home() / ".cache" / "selenium" / "geckodriver"
  drivers = list(cache_dir.rglob("geckodriver.exe"))
  if not drivers:
    return None
  latest = max(drivers, key=lambda p: p.stat().st_mtime)
  return str(latest)

def get_tasks():
    print("🎯 Landed on Moodle main system! ")
    #waiting for page to load
    try:
        WebDriverWait(driver, 20).until(EC.presence_of_element_located((By.ID, "page-header")))
    except TimeoutException:
        print("timeout error")
        sys.exit(1)
    #page loaded - check for no tasks case
    try:
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "action_div")))
    except TimeoutException:
        print("no tasks today")
        return []

    root_html = driver.page_source
    data = soup(root_html, features="html.parser")
    # # Search for any element containing your specific target attribute anywhere on the page
    all_tasks = data.find_all("div", id="action_div")

    print(f"🎉 Final Calibration Readout: Total tasks harvested: {len(all_tasks)}")
    return list(all_tasks)

def enter_login_details(username,Id,password):
    input_element = driver.find_element(By.ID, "Ecom_User_ID")
    input_element.send_keys(username)
    input_element = driver.find_element(By.ID, "Ecom_User_Pid")
    input_element.send_keys(Id)
    input_element = driver.find_element(By.ID, "Ecom_Password")
    input_element.send_keys(password)


driver = None
try:
    #loading personal info
    load_dotenv()
    uni_username = os.environ.get("uni_username")
    uni_ID = os.environ.get("uni_ID")
    uni_password = os.environ.get("uni_password")
    #init browser
    options = Options()
    if "--headless" in sys.argv:
        options.add_argument("--headless")
    try:
        driver = webdriver.Firefox(options=options)
    except Exception:
        cached_driver = get_cached_geckodriver()
        if not cached_driver:
            raise
        driver = webdriver.Firefox(service = Service(executable_path=cached_driver), options = options)
    #click sign in + wait to load
    driver.get("https://moodle.tau.ac.il/my/")
    login_url = "https://moodle.tau.ac.il/login/index.php"
    login_link = WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.XPATH, f"//a[@href='{login_url}']"))
    )
    login_link.click()

    # fill login form
    username_field = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.ID, "Ecom_User_ID"))
        )

    enter_login_details(uni_username,uni_ID,uni_password)

    login_btn = driver.find_element(By.ID,"loginButton")
    login_btn.click()
    print("Login button clicked - waiting for confirmation")
    try:
        WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.ID, "user-menu-toggle")))
    except TimeoutException:
        print("failed to log in")
        driver.quit()
        sys.exit(1)

    print("Successfully logged in!")

except  WebDriverException:
    print(f"An error occurred during the moodle automation")
    traceback.print_exc()
    if driver:
        driver.quit()
    sys.exit(1)







