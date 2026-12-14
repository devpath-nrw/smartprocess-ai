"""Opt-in Edge check against a running application with the Ollama provider."""
import os

import pytest


@pytest.mark.skipif(os.environ.get("RUN_BROWSER_LAYOUT") != "1", reason="Requires Edge and running app")
def test_full_analysis_method_at_narrow_widths():
    from playwright.sync_api import expect, sync_playwright

    with sync_playwright() as driver:
        browser = driver.chromium.launch(channel="msedge")
        page = browser.new_page(viewport={"width": 1280, "height": 900}, locale="de-DE")
        page.goto("http://localhost:8517")
        page.get_by_text("Neue Anfrage", exact=True).first.click(timeout=60000)
        page.get_by_label("Betreff").fill("Abnahme · Doppelte Abschlagszahlung")
        page.get_by_label("Anfragetext").fill("Der Abschlag für meinen Vertrag DEMO-2026 wurde doppelt abgebucht.")
        page.get_by_role("button", name="Erfassen und analysieren").click()
        label = page.locator(".st-key-analysis_method").get_by_text("Lokales Sprachmodell", exact=True)
        expect(label).to_be_visible(timeout=180000)
        for width in (1280, 900, 768, 390, 320):
            page.set_viewport_size({"width": width, "height": 900})
            label.scroll_into_view_if_needed()
            # Every text fragment must fit its card, including a wrapped second line.
            assert label.evaluate("""el => {
                const card = el.closest('.st-key-analysis_method').getBoundingClientRect();
                const range = document.createRange();
                range.selectNodeContents(el);
                return [...range.getClientRects()].every(r => r.width > 0 &&
                    r.left >= card.left - 1 && r.right <= Math.min(card.right, innerWidth) + 1 &&
                    r.bottom <= card.bottom + 1);
            }"""), f"Analyseverfahren abgeschnitten bei {width} px"
        browser.close()
