"""Знімки екрана інтерфейсу MedBook для звіту та README.

Перед запуском:  flask --app run seed  і  python run.py  (сервер на http://127.0.0.1:8000)
Запуск:          python scripts/screenshots.py  [base_url]  [out_dir]
Потрібен Playwright:  pip install playwright && playwright install chromium
"""
from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "docs/screenshots")
OUT.mkdir(parents=True, exist_ok=True)
CHROME = "/usr/bin/google-chrome"


def shot(page: Page, name: str, full: bool = False) -> None:
    page.wait_for_timeout(500)
    page.screenshot(path=str(OUT / f"{name}.png"), full_page=full)
    print("saved", name)


def go(page: Page, hash_path: str) -> None:
    page.goto(f"{BASE}/#{hash_path}")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(600)


def login(page: Page, email: str, password: str) -> None:
    go(page, "/login")
    page.fill("input[name=email]", email)
    page.fill("input[name=password]", password)
    page.click("button[type=submit]")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(900)


def main() -> None:
    with sync_playwright() as p:
        kwargs = {"executable_path": CHROME} if Path(CHROME).exists() else {}
        # українська локаль для полів дати/часу (дд.мм.рррр, 24 год)
        browser = p.chromium.launch(args=["--lang=uk-UA"], env={"LANGUAGE": "uk", "LANG": "uk_UA.UTF-8"}, **kwargs)
        def fresh_page() -> Page:
            """Окремий контекст браузера для кожної ролі — чисте сховище сесії."""
            ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1.5,
                                      locale="uk-UA", timezone_id="Europe/Kyiv")
            return ctx.new_page()

        page = fresh_page()

        # ---------------- гість
        go(page, "/")
        shot(page, "01_home")
        go(page, "/doctors")
        shot(page, "02_doctors")
        go(page, "/login")
        shot(page, "09_login")
        go(page, "/register")
        shot(page, "10_register")

        # ---------------- пацієнт
        page = fresh_page()
        login(page, "patient@medbook.ua", "patient123")
        go(page, "/doctors")
        page.locator(".doctor-card", has_text="Мельник").first.click()
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(800)
        free = page.locator(".slot-grid button:not([disabled])")
        free.nth(min(1, free.count() - 1)).click()
        page.fill("textarea", "Кашель і температура третій день")
        page.wait_for_timeout(300)
        shot(page, "03_doctor_booking")
        page.get_by_role("button", name="Записатися на прийом").click()
        page.wait_for_timeout(700)
        shot(page, "04_booking_confirm")
        page.locator(".modal button.btn-primary, [role=dialog] button.btn-primary").last.click()
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1200)
        go(page, "/my/appointments")
        shot(page, "05_my_appointments")
        go(page, "/my/appointments?scope=past")
        shot(page, "06_history")
        go(page, "/my/notifications")
        shot(page, "07_notifications")
        go(page, "/my/profile")
        shot(page, "08_profile")

        # ---------------- лікар
        page = fresh_page()
        login(page, "o.kovalenko@medbook.ua", "doctor123")
        go(page, "/doctor/schedule")
        shot(page, "11_doctor_schedule")
        complete = page.get_by_role("button", name="Завершити")
        if complete.count():
            complete.first.click()
            page.wait_for_timeout(500)
            page.locator("textarea").last.fill("ГРВІ, легкий перебіг. Рекомендовано рясне пиття, відпочинок; "
                                               "контрольний огляд через 5 днів.")
            shot(page, "12_doctor_complete")
            page.get_by_role("button", name="Завершити прийом").click()
            page.wait_for_timeout(1200)
        go(page, "/doctor/history")
        shot(page, "13_doctor_history")

        # ---------------- адміністратор
        page = fresh_page()
        login(page, "admin@medbook.ua", "admin123")
        go(page, "/admin")
        shot(page, "14_admin_dashboard")
        go(page, "/admin/doctors")
        shot(page, "15_admin_doctors")
        page.get_by_role("button", name="Редагувати").first.click()
        page.wait_for_timeout(700)
        shot(page, "16_admin_doctor_edit")
        page.keyboard.press("Escape")
        go(page, "/admin/appointments")
        shot(page, "17_admin_appointments")
        go(page, "/admin/patients")
        shot(page, "18_admin_patients")
        page.get_by_role("button", name="Додати пацієнта").click()
        page.wait_for_timeout(500)
        page.fill(".modal input[name=full_name]", "Литвиненко Оксана Петрівна")
        page.fill(".modal input[name=email]", "o.lytvynenko@example.com")
        page.fill(".modal input[name=phone]", "+380631234567")
        page.fill(".modal input[name=birth_date]", "1987-05-14")
        shot(page, "18b_admin_patient_new")
        page.keyboard.press("Escape")
        go(page, "/admin/specializations")
        shot(page, "19_admin_specializations")
        go(page, "/admin/reports")
        shot(page, "20_admin_reports", full=True)
        page.get_by_role("tab", name="Завантаженість лікарів").click()
        page.wait_for_timeout(1200)
        shot(page, "21_admin_workload", full=True)
        page.get_by_role("tab", name="Нові пацієнти").click()
        page.wait_for_timeout(1200)
        shot(page, "22_admin_new_patients", full=True)
        go(page, "/admin/notifications")
        shot(page, "23_admin_notifications")
        go(page, "/admin/audit")
        shot(page, "24_admin_audit")
        go(page, "/admin/settings")
        shot(page, "25_admin_settings")
        browser.close()


if __name__ == "__main__":
    main()
