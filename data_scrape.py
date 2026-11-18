from bs4 import BeautifulSoup as soup
from selenium import webdriver
from selenium.webdriver.common.by import By
import os
import sys
from dotenv import load_dotenv
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.firefox.options import Options
from selenium.common.exceptions import TimeoutException


def get_tasks():
    WebDriverWait(driver, 15).until(
        EC.url_contains("moodle")
    )

    print("🎯 Landed on Moodle main system! ")
    try:
        WebDriverWait(driver, 15).until(EC.element_to_be_clickable((By.ID, "action_div")))
    except TimeoutException:
        print("no tasks today")
        return []
    root_html = driver.page_source
    data = soup(root_html, features="html.parser")
    # # Search for any element containing your specific target attribute anywhere on the page
    all_tasks = data.find_all("div", id="action_div")

    if not all_tasks:
        print("no tasks today")
        return []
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
    driver = webdriver.Firefox(options=options)
    #click sign in + wait to load
    driver.get("https://moodle.tau.ac.il/my/")
    login_url = "https://moodle.tau.ac.il/login/index.php"
    login_link = WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.XPATH, f"//a[@href='{login_url}']"))
    )
    login_link.click()
    print("Successfully clicked the login button!")

    # fill login form
    username_field = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.ID, "Ecom_User_ID"))
        )

    enter_login_details(uni_username,uni_ID,uni_password)

    driver.implicitly_wait(3)
    input_element = driver.find_element(By.ID,"loginButton")
    input_element.click()
    print("Login link clicked! Waiting for credentials page form to load...")





except  Exception as e:
    print(f"An error occurred during the automation sequence: {e}")
    if driver:
        driver.quit()
    sys.exit(1)







