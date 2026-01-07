import os
import time
from typing import List, Optional

import requests
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from config import CHROME_DRIVER, CHROME_EXECUTABLE
from mailtm_client import MailTmClient


def _start_driver() -> webdriver.Chrome:
    options = webdriver.ChromeOptions()
    if os.path.exists(CHROME_EXECUTABLE):
        options.binary_location = CHROME_EXECUTABLE

    service = None
    if os.path.exists(CHROME_DRIVER):
        service = Service(CHROME_DRIVER)

    driver = webdriver.Chrome(service=service, options=options)
    driver.set_window_size(1100, 900)
    return driver


def _find_otp_inputs(driver: webdriver.Chrome) -> List:
    hidden = driver.find_element(By.CSS_SELECTOR, "input[name='otpCode'][type='hidden']")
    form = hidden.find_element(By.XPATH, "./ancestor::form[1]")
    inputs = form.find_elements(By.CSS_SELECTOR, "input[maxlength='1'][type='text']")
    visible = [el for el in inputs if el.is_displayed() and el.is_enabled()]
    return visible


def _fill_otp(inputs: List, code: str) -> None:
    if len(code) != 6:
        raise ValueError(f"OTP code must be 6 chars, got: {code}")
    if len(inputs) < 6:
        raise RuntimeError(f"Expected at least 6 OTP inputs, got: {len(inputs)}")

    for i, ch in enumerate(code[:6]):
        el = inputs[i]
        el.click()
        try:
            el.clear()
        except Exception:
            pass
        el.send_keys(ch)


def _wait_button_enabled(driver: webdriver.Chrome, timeout: int = 30):
    btn = driver.find_element(By.CSS_SELECTOR, "form button[type='submit']")

    def _enabled(_):
        return btn.is_displayed() and btn.is_enabled() and (btn.get_attribute("disabled") is None)

    WebDriverWait(driver, timeout).until(_enabled)
    return btn


def _set_hidden_otp_code(driver: webdriver.Chrome, code: str) -> None:
    hidden = driver.find_element(By.CSS_SELECTOR, "input[name='otpCode'][type='hidden']")
    driver.execute_script("arguments[0].value = arguments[1];", hidden, code)


def _fallback_get_otp_from_test_server(base_url: str, email: str) -> Optional[str]:
    try:
        resp = requests.get(
            f"{base_url.rstrip('/')}/__debug/last_otp",
            params={"email": email},
            timeout=10,
        )
        resp.raise_for_status()
        code = (resp.text or "").strip()
        if code:
            return code
        return None
    except Exception:
        return None


def main() -> None:
    base_url = os.environ.get("OTP_TEST_BASE_URL", "http://127.0.0.1:8787").rstrip("/")

    mail = MailTmClient()
    account = mail.create_account()
    print(f"[demo] mail.tm address: {account.address}")

    driver = _start_driver()
    wait = WebDriverWait(driver, 30)

    try:
        driver.get(f"{base_url}/account/register")

        email_input = wait.until(EC.presence_of_element_located((By.NAME, "email")))
        email_input.clear()
        email_input.send_keys(account.address)

        submit = driver.find_element(By.CSS_SELECTOR, "form button[type='submit']")
        submit.click()

        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[name='otpCode'][type='hidden']")))

        code = mail.wait_for_6digit_code(timeout_seconds=300, poll_interval_seconds=3)
        if not code:
            fallback = os.environ.get("OTP_TEST_FALLBACK_DEBUG", "0") == "1"
            if fallback:
                code = _fallback_get_otp_from_test_server(base_url, account.address)
                print(f"[demo] fallback code from test server: {code}")

        if not code:
            raise RuntimeError(
                "OTP not received. If you are not using SMTP, send an email that contains the 6-digit code (printed by otp_test_server.py) to the mail.tm address shown above, then re-run. "
                "Alternatively enable OTP_TEST_FALLBACK_DEBUG=1."
            )

        otp_inputs = _find_otp_inputs(driver)
        _fill_otp(otp_inputs, code)

        # Some OTP UIs compute the hidden field via JS events. Force-set it to be safe.
        _set_hidden_otp_code(driver, code)

        btn = _wait_button_enabled(driver, timeout=30)
        btn.click()

        WebDriverWait(driver, 60).until(lambda d: "/profile" in d.current_url)
        print(f"[demo] success, current url: {driver.current_url}")

        time.sleep(2)

    finally:
        try:
            driver.quit()
        except Exception:
            pass


if __name__ == "__main__":
    main()
