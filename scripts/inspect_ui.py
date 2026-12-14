"""Inspect the running demo in Edge and capture comparable portfolio views."""
import argparse
from pathlib import Path

import httpx
from playwright.sync_api import Page, expect, sync_playwright


WIDTHS = (320, 390, 768, 900, 1280, 1440, 1920)
DESKTOP = {"width": 1440, "height": 1000}


def ready(page: Page) -> None:
    expect(page.locator('[data-test-script-state="notRunning"]')).to_be_visible(timeout=180_000)
    expect(page.get_by_test_id("stException")).to_have_count(0)
    page.evaluate("document.fonts.ready")
    page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")


def top(page: Page) -> None:
    page.get_by_test_id("stMain").evaluate("el => el.scrollTo(0, 0)")


def capture(page: Page, directory: Path, name: str) -> None:
    ready(page)
    page.screenshot(path=directory / f"{name}.png", animations="disabled")


def resize(page: Page, size: dict[str, int]) -> None:
    page.set_viewport_size(size)
    ready(page)
    # Streamlit reflows the sidebar and resizes its canvas tables asynchronously.
    page.evaluate("""() => Promise.allSettled(document.getAnimations()
        .filter(a => a.effect.getTiming().iterations === 1).map(a => a.finished))""")
    page.wait_for_function("""() => {
        const main = document.querySelector('[data-testid="stMain"]');
        return document.documentElement.scrollWidth <= innerWidth + 2 &&
               main.scrollWidth <= main.clientWidth + 2;
    }""", timeout=5000)
    ready(page)


def check_dashboard(page: Page) -> None:
    """Check the chart after Vega and the sidebar finish resizing."""
    panel = page.locator(".st-key-status_panel")
    total = page.locator(".st-key-kpi_total").get_by_test_id("stMetricValue").inner_text()
    expect(panel.locator("svg text")).to_have_text([total, "Vorgänge"])
    page.wait_for_function("""() => {
        const panel = document.querySelector('.st-key-status_panel');
        const svg = panel.querySelector('svg.marks');
        const card = panel.getBoundingClientRect();
        const view = svg.getBoundingClientRect();
        const ring = svg.querySelector('.mark-arc').getBoundingClientRect();
        const middle = box => (box.left + box.right) / 2;
        return Math.abs(middle(card) - middle(ring)) < 2 &&
               Math.abs(ring.width - ring.height) < 2 &&
               ring.top >= view.top && ring.bottom <= view.bottom &&
               [...svg.querySelectorAll('text')].every(label =>
                   Math.abs(middle(label.getBoundingClientRect()) - middle(ring)) < 2);
    }""", timeout=5000)
    assert page.locator("h1").evaluate("""el =>
        el.getBoundingClientRect().top >= document.querySelector('header').getBoundingClientRect().bottom
    """), "Dashboard title overlaps header"
    assert panel.locator("svg .mark-arc path").evaluate_all("""paths =>
        paths.length > 0 && paths.every(p => parseFloat(getComputedStyle(p).strokeWidth) === 0)
    """), "Unexpected segment borders"


def inspect(page: Page, name: str, directory: Path, verify: bool) -> None:
    ready(page)
    if verify:
        for width in WIDTHS:
            print(f"Checking {name} at {width}px", flush=True)
            resize(page, {"width": width, "height": 900})
            top(page)
            if name == "dashboard":
                check_dashboard(page)
            if width in (320, 900):
                capture(page, directory, f"{name}-{width}")
            if name == "review":
                for key in ("analysis_method", "analysis_reference"):
                    card = page.locator(f".st-key-{key}")
                    expect(card).to_be_visible()
                    assert card.evaluate("""el => {
                        const range = document.createRange();
                        range.selectNodeContents(el.querySelector('strong'));
                        const box = el.getBoundingClientRect();
                        return [...range.getClientRects()].every(r => r.left >= box.left - 1 &&
                            r.right <= box.right + 1 && r.bottom <= box.bottom + 1);
                    }"""), f"Clipped {key} at {width}px"
                boxes = [page.locator(f".st-key-{k}").bounding_box()
                         for k in ("analysis_method", "analysis_reference")]
                assert abs(boxes[0]["height"] - boxes[1]["height"]) <= 2, (width, boxes)
                draft = page.get_by_label("Antwortentwurf")
                expect(draft).to_be_editable()
                page.wait_for_function("""() => {
                    const el = document.querySelector('textarea[aria-label="Antwortentwurf"]');
                    return el.scrollHeight <= el.clientHeight + 2;
                }""", timeout=5000)
                if width == 320:
                    draft.evaluate("el => el.scrollIntoView({block: 'center'})")
                    capture(page, directory, "draft-320")
        print(f"{name}: verified at {WIDTHS}", flush=True)
    resize(page, DESKTOP)
    top(page)
    capture(page, directory, name)


def navigate(page: Page, name: str) -> None:
    page.get_by_test_id("stSidebar").get_by_text(name, exact=True).click()
    ready(page)


def inspect_app(url: str, api: str, case_id: int, directory: Path, verify: bool) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    with httpx.Client(base_url=api) as client:
        response = client.get(f"/inquiries/{case_id}")
        response.raise_for_status()
        case = response.json()
        matches = client.get("/inquiries", params={"q": case["subject"], "limit": 15}).json()
        if not any(row["id"] == case_id for row in matches):
            raise ValueError("Choose a case within the first page of matches for its subject.")
        metrics = client.get("/metrics").json()
        latest = client.get("/inquiries", params={"limit": 5}).json()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge")
        page = browser.new_page(viewport=DESKTOP, locale="de-DE")
        page.set_default_timeout(30_000)
        expect.set_options(timeout=60_000)
        page.goto(url)
        expect(page.get_by_test_id("stMetricValue").first).to_be_visible()
        total = page.get_by_test_id("stMetric").filter(has=page.get_by_text("Vorgänge gesamt", exact=True))
        expect(total.get_by_test_id("stMetricValue")).to_have_text(str(metrics["total"]))
        expect(page.get_by_test_id("stDataFrame")).to_be_visible()
        inspect(page, "dashboard", directory, verify)
        phone = browser.new_page(viewport={"width": 390, "height": 844}, locale="de-DE", is_mobile=True)
        phone.goto(url)
        expect(phone.get_by_test_id("stMetricValue").first).to_have_text(str(metrics["total"]))
        capture(phone, directory, "mobile")
        phone.close()

        if verify:
            # Streamlit paints the table on a canvas. At the fixed desktop size,
            # click the number header, then the first row's explicit action.
            table = page.get_by_test_id("stDataFrame")
            table.click(position={"x": 120, "y": 18})
            ready(page)
            expect(page.get_by_role("heading", name="Letzte Anfragen")).to_be_visible()
            table.click(position={"x": 48, "y": 53})
            first = min(row["id"] for row in latest)
            expect(page.get_by_role("heading", name=f"Vorgang #{first}", exact=True)).to_be_visible()
            page.get_by_role("button", name="← Zur Vorgangsliste").click()
        else:
            navigate(page, "Vorgänge")
        expect(page.get_by_role("heading", name="Vorgänge", exact=True)).to_be_visible()
        inspect(page, "cases", directory, verify)
        search = page.get_by_label("Vorgänge durchsuchen")
        search.fill(case["subject"])
        search.press("Enter")
        chosen = page.get_by_role("combobox", name="Vorgang zur Bearbeitung")
        expected = f"#{case_id} · {case['subject']}"
        # Repeated acceptance runs can produce identical subjects with different IDs.
        first_match = f"#{matches[0]['id']} · {matches[0]['subject']}"
        expect(chosen).to_have_value(first_match)
        ready(page)
        if expected != first_match:
            chosen.click()
            page.get_by_role("option", name=expected, exact=True).click()
        expect(chosen).to_have_value(expected)
        page.get_by_role("button", name="Vorgang öffnen").click()
        expect(page.get_by_role("heading", name=f"Vorgang #{case_id}", exact=True)).to_be_visible()
        inspect(page, "review", directory, verify)
        page.get_by_label("Antwortentwurf").evaluate("el => el.scrollIntoView({block: 'center'})")
        capture(page, directory, "draft")

        navigate(page, "Neue Anfrage")
        expect(page.get_by_role("heading", name="Neue Anfrage", exact=True)).to_be_visible()
        page.get_by_role("button", name="Synthetisches Beispiel einsetzen").click()
        expect(page.get_by_label("Betreff")).to_have_value("Abschlag für DEMO-1042 prüfen")
        inspect(page, "intake", directory, verify)

        navigate(page, "Wissensbasis")
        expect(page.get_by_role("tab", name="Wissenssuche")).to_be_visible()
        page.get_by_label("Frage zum Dokumentenbestand").fill("Welche Prüffrist gilt für den Testauftrag?")
        page.get_by_role("button", name="Antwort suchen").click()
        expect(page.get_by_role("heading", name="Antwort", exact=True)).to_be_visible(timeout=180_000)
        source = page.get_by_test_id("stExpander").first
        source.locator("summary").click()
        expect(source.get_by_role("button", name="Gespeicherte Fundstelle öffnen")).to_be_visible()
        inspect(page, "knowledge", directory, verify)
        page.get_by_role("tab", name="Dokumente", exact=True).click()
        expect(page.get_by_role("heading", name="Dokumentenbestand", exact=True)).to_be_visible()
        inspect(page, "documents", directory, verify)
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8517")
    parser.add_argument("--api", default="http://localhost:8017")
    parser.add_argument("--case-id", type=int, required=True, help="Existing pending synthetic inquiry with a draft")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--verify", action="store_true", help="Run responsive checks on the redesigned views")
    args = parser.parse_args()
    inspect_app(args.url, args.api, args.case_id, args.output, args.verify)
