"""Browser acceptance check on a running demo with synthetic data; optional Playwright dependency."""
import argparse
from pathlib import Path
import sys
import uuid

import httpx
from playwright.sync_api import Page, expect, sync_playwright

from demo_cases import seed

ROOT = Path(__file__).resolve().parents[1]


def navigate(page: Page, destination: str) -> None:
    label = page.get_by_text(destination, exact=True).first
    label.click()


def capture(page: Page, directory: Path, name: str) -> None:
    expect(page.get_by_test_id("stException")).to_have_count(0)
    page.screenshot(path=directory / f"{name}.png", animations="disabled")


def check(url: str, api: str, directory: Path, channel: str | None) -> None:
    expect.set_options(timeout=45_000)
    seed(api)
    directory.mkdir(parents=True, exist_ok=True)
    tag = uuid.uuid4().hex[:8]
    subject = f"Demo-Abrechnung · {tag}"
    with sync_playwright() as driver:
        browser = driver.chromium.launch(channel=channel, headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1050}, locale="de-DE")
        page.set_default_timeout(30_000)
        page.goto(url)
        expect(page.get_by_role("heading", name="Prozessübersicht")).to_be_visible()
        expect(page.get_by_text("Letzte Anfragen", exact=True)).to_be_visible()
        expect(page.get_by_test_id("stDataFrame")).to_be_visible()
        capture(page, directory, "dashboard")

        navigate(page, "Neue Anfrage")
        expect(page.get_by_role("heading", name="Neue Anfrage")).to_be_visible()
        page.get_by_role("button", name="Erfassen und analysieren").click()
        expect(page.get_by_text("Bitte fülle Betreff und Anfragetext aus.")).to_be_visible()
        page.get_by_role("button", name="Synthetisches Beispiel einsetzen").click()
        expect(page.get_by_label("Betreff")).to_have_value("Abschlag für DEMO-1042 prüfen")
        capture(page, directory, "intake")
        page.get_by_label("Betreff").fill(subject)
        page.get_by_role("button", name="Erfassen und analysieren").click()
        expect(page.get_by_text(subject, exact=True)).to_be_visible(timeout=180_000)
        capture(page, directory, "review")
        page.get_by_role("button", name="Zur Überarbeitung", exact=True).click()
        expect(page.get_by_text("Prüfkürzel und Entwurf sind erforderlich.", exact=False)).to_be_visible()
        history = page.get_by_test_id("stExpander")
        before_analysis = history.count()
        page.get_by_role("button", name="Analyse erneut ausführen").click()
        expect(history).to_have_count(before_analysis + 1, timeout=180_000)
        page.get_by_label("Prüfkürzel").fill("DEMO-BROWSER")
        page.get_by_role("textbox", name="Entscheidungsnotiz", exact=True).fill("Bitte Differenz berechnen.")
        page.get_by_role("button", name="Zur Überarbeitung", exact=True).click()
        expect(page.get_by_text("In Überarbeitung", exact=False).first).to_be_visible()
        page.get_by_label("Prüfkürzel").fill("DEMO-BROWSER")
        page.get_by_role("textbox", name="Entscheidungsnotiz", exact=True).fill("Korrigierten Entwurf geprüft.")
        page.get_by_role("button", name="Freigeben", exact=True).click()
        expect(page.get_by_text("Freigegebener Entwurf", exact=True)).to_be_visible()
        page.get_by_role("button", name="← Zur Vorgangsliste").click()
        status_filter = page.get_by_role("combobox", name="Status", exact=True)
        status_filter.click()
        page.get_by_role("option", name="Freigegeben", exact=True).click()
        query = page.get_by_label("Vorgänge durchsuchen")
        query.fill(tag)
        query.press("Enter")
        expect(page.get_by_test_id("stDataFrame")).to_be_visible()
        expect(page.get_by_test_id("stDataFrame").get_by_text(subject, exact=True)).to_have_count(1)
        capture(page, directory, "cases")
        page.get_by_role("button", name="Vorgang öffnen").click()
        expect(page.get_by_text("Freigegebener Entwurf", exact=True)).to_be_visible()

        navigate(page, "Wissensbasis")
        page.get_by_role("tab", name="Dokumente", exact=True).click()
        filename = f"Demo-Prueffrist-{tag}.txt"
        page.locator("input[type=file]").set_input_files({
            "name": filename, "mimeType": "text/plain",
            "buffer": "Die synthetische Prüffrist für den Testauftrag beträgt sieben Werktage.".encode(),
        })
        page.get_by_role("button", name="Dokument einlesen").click()
        expect(page.get_by_text("Abschnitten eingelesen.", exact=False)).to_be_visible()
        page.get_by_role("tab", name="Wissenssuche").click()
        page.get_by_label("Frage zum Dokumentenbestand").fill("Prüffrist Testauftrag")
        page.get_by_role("button", name="Antwort suchen").click()
        expect(page.get_by_text("Antwort", exact=True)).to_be_visible()
        source = page.locator('[data-testid="stExpander"] details summary').first
        source.click()
        page.get_by_role("button", name="Gespeicherte Fundstelle öffnen").first.click()
        expect(page.get_by_text("sieben Werktage", exact=False).last).to_be_visible()
        capture(page, directory, "knowledge")
        with httpx.Client(base_url=api) as client:
            response = client.get("/inquiries", params={"q": subject})
            response.raise_for_status()
            assert response.json()[0]["status"] == "approved"

        phone = browser.new_page(viewport={"width": 390, "height": 844}, locale="de-DE", is_mobile=True)
        phone.goto(url)
        expect(phone.get_by_text("Letzte Anfragen", exact=True)).to_be_attached()
        if phone.get_by_test_id("stSidebar").is_visible():
            collapse = phone.get_by_test_id("stSidebarCollapseButton")
            if collapse.is_visible():
                collapse.locator("button").click()
        expect(phone.get_by_role("heading", name="Prozessübersicht")).to_be_visible()
        assert phone.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 2")
        capture(phone, directory, "mobile")
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8517")
    parser.add_argument("--api", default="http://127.0.0.1:8017")
    parser.add_argument("--output", type=Path, default=ROOT / "docs" / "screenshots")
    parser.add_argument("--channel", default="msedge" if sys.platform == "win32" else None)
    args = parser.parse_args()
    check(args.url, args.api, args.output, args.channel)
