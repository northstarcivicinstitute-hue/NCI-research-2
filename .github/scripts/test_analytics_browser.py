"""Run real Chromium against the candidate site; intercept all network traffic.

This test checks browser consent, accessibility behavior and the controller queue.
The Google loader is a stub: this does not certify Google delivery or GA4 settings.
"""
from pathlib import Path
from urllib.parse import urlsplit, unquote
import mimetypes
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[2]
ORIGIN = "https://nciresearch.org"
KEY = "nci.analytics.v2"
ID = "G-TNP9QNW082"
STUDY = "/buy-outcomes-not-technology-2026-12-27"
COLLEGE_STUDY = "/federal-college-sports-michigan-s4668-2026-12-27-rev2"
CURRENT_EDITIONS = (
    ("/buy-outcomes-not-technology-2026-12-27", "/buy-outcomes-not-technology.html"),
    ("/surveillance-pricing-michigan-2026-12-28", "/surveillance-pricing-michigan.html"),
    ("/federal-college-sports-michigan-s4668-2026-12-27-rev2", "/federal-college-sports-michigan-s4668.html"),
    ("/youth-sports-gambling-exposure-michigan-2026-12-27", "/youth-sports-gambling-exposure-michigan.html"),
    ("/beyond-the-alert-gunshot-detection-2026-12-27", "/beyond-the-alert-gunshot-detection.html"),
    ("/miui-transition-first-month-2026-12-27", "/miui-transition-first-month.html"),
    ("/brief-prediction-markets-risk-ownership-2027-01-01-corrected", "/brief-prediction-markets-risk-ownership.html"),
)

HOME_LINKS = (("camera", True), ("data_center", True), ("youth_sports", True), ("next_play", False))

def check_home_interest(context, events, page, ready):
    """Homepage headings: fixed event names, once per page load, only after Allow."""
    def interest():
        return [x for x in events() if x["name"].startswith("home_")]
    def open_home(choice):
        # Leave first, for a page on this site without the tracker. Otherwise it could see the changed
        # choice and reload mid-step, and reopening the same address with a #section would not reload it.
        page.goto(ORIGIN + "/robots.txt")
        page.evaluate("(c) => c ? localStorage.setItem('nci.analytics.v2', JSON.stringify({choice:c, until:Date.now()+86400000})) : localStorage.removeItem('nci.analytics.v2')", choice)
        page.goto(ORIGIN + "/?email=synthetic%40example.invalid#top", wait_until="load")
        ready()
        page.evaluate("document.addEventListener('click', e => { if (e.target.closest('a')) e.preventDefault(); })")
    def use_all():
        for key, _ in HOME_LINKS:
            link = page.locator(f'#work a[data-nci-focus="{key}"]')
            expect(link).to_have_count(1)
            link.scroll_into_view_if_needed()
            page.wait_for_timeout(120)
            for _ in range(2):
                link.focus()
                page.keyboard.press("Enter")
    for choice in ("", "decline"):
        open_home(choice)
        use_all()
        assert events() == [], choice
    open_home("allow")
    use_all()
    expected = sorted(f"home_{key}_{kind}" for key, shown in HOME_LINKS
                      for kind in (("shown", "click") if shown else ("click",)))
    assert sorted(x["name"] for x in interest()) == expected, interest()
    for item in interest():
        assert item["params"] == {"page_location": ORIGIN + "/", "page_path": "/", "page_referrer": ""}, item
    assert "synthetic" not in str(events())
    # A sports brief under Latest research is not a "What we study" heading.
    count = len(interest())
    page.locator('#briefs a[href="/brief-prediction-markets-risk-ownership.html"]').first.focus()
    page.keyboard.press("Enter")
    assert len(interest()) == count
    # Scrolling into view counts a display without any selection.
    open_home("allow")
    page.locator('#work a[data-nci-focus="youth_sports"]').scroll_into_view_if_needed()
    page.wait_for_function("window.dataLayer.some(x => x[1] === 'home_youth_sports_shown')")
    assert not any(x["name"].endswith("_click") for x in interest())
    # Withdrawing consent stops the counts at once.
    # One step, not two: the page also rechecks consent every second and on scroll, and could reload in between.
    with page.expect_navigation(wait_until="load"):
        page.evaluate("localStorage.setItem('nci.analytics.v2', JSON.stringify({choice:'decline', until:Date.now()+86400000})); window.dispatchEvent(new Event('focus'))")
    ready()
    assert events() == []
    # Restore the consent that the following library checks rely on.
    page.evaluate("localStorage.setItem('nci.analytics.v2', JSON.stringify({choice:'allow', until:Date.now()+86400000}))")

def run(browser, mobile=False):
    context = browser.new_context(
        viewport={"width": 390, "height": 844} if mobile else {"width": 1280, "height": 900},
        service_workers="block",
    )
    google_requests = []
    external_requests = []

    def intercept(route):
        u = urlsplit(route.request.url)
        if u.hostname in ("www.googletagmanager.com", "www.google-analytics.com", "region1.google-analytics.com"):
            google_requests.append(route.request.url)
            route.fulfill(status=200, content_type="application/javascript", body="/* intercepted Google loader */")
            return
        if u.hostname != "nciresearch.org":
            external_requests.append(route.request.url)
            route.abort()
            return
        path = (ROOT / unquote(u.path).lstrip("/")).resolve()
        if not path.is_relative_to(ROOT):
            route.fulfill(status=403)
        elif path == ROOT:
            route.fulfill(path=str(ROOT / "index.html"))
        elif path.is_file():
            if path.suffix in (".pdf", ".docx"):
                # Avoid opening a PDF viewer or downloading a file during the test.
                route.fulfill(status=204, body="")
            else:
                route.fulfill(path=str(path), content_type=mimetypes.guess_type(str(path))[0] or "application/octet-stream")
        else:
            route.fulfill(status=404)

    context.route("**/*", intercept)
    page = context.new_page()
    def events():
        return page.evaluate("Array.from(window.dataLayer || []).filter(x => x[0] === 'event').map(x => ({name:x[1], params:x[2]}))")
    def ready():
        page.wait_for_function("!!window.NCIAnalytics")
    def open_page():
        page.goto(ORIGIN + "/briefs.html?email=synthetic%40example.invalid#test", wait_until="domcontentloaded")
        ready()
    open_page()
    allow = page.get_by_role("button", name="Allow analytics", exact=True)
    decline = page.get_by_role("button", name="Decline analytics", exact=True)
    settings = page.get_by_role("button", name="Analytics settings", exact=True)
    expect(allow).to_be_visible()
    assert google_requests == [] and events() == []
    decline.focus()
    page.keyboard.press("Enter")
    expect(allow).to_be_hidden()
    assert google_requests == [] and events() == []
    assert page.evaluate("document.activeElement.tagName") == "MAIN"
    settings.click()
    expect(allow).to_be_focused()
    page.keyboard.press("Enter")
    page.wait_for_function("window.dataLayer && window.dataLayer.some(x => x[0] === 'event')")
    expect(allow).to_be_hidden()
    expect(settings).to_be_focused()
    # The script load is asynchronous: wait for its intercepted request.
    page.wait_for_function("Array.from(document.scripts).some(x => x.src.includes('googletagmanager.com/gtag/js'))")
    assert len([x for x in events() if x["name"] == "page_view"]) == 1
    assert events()[0]["params"]["page_location"] == ORIGIN + "/briefs.html"
    assert "synthetic" not in str(events())
    # Prevent navigation, not the capture-phase analytics listener.
    page.evaluate("document.addEventListener('click', e => { if (e.target.closest('a')) e.preventDefault(); })")
    for study, _ in CURRENT_EDITIONS:
        for suffix in (".pdf", ".docx"):
            assert (ROOT / (study + suffix).lstrip("/")).is_file()
            link = page.locator('a[href="' + study + suffix + '"]').first
            expect(link).to_be_visible()
            link.focus()
            page.keyboard.press("Enter")
    docs = [x for x in events() if x["name"] == "research_document_click"]
    assert len(docs) == len(CURRENT_EDITIONS)
    assert all(set(x["params"]) == {"page_location", "page_path", "page_referrer"} for x in docs)
    assert STUDY not in str(docs) and COLLEGE_STUDY not in str(docs)

    assert all(study not in str(docs) for study, _ in CURRENT_EDITIONS)
    # Exercise actual direct-entry research pages and their current PDF/Word links.
    for study, article in CURRENT_EDITIONS:
        page.goto(ORIGIN + article + "?synthetic=private#test", wait_until="domcontentloaded")
        ready()
        assert page.locator("body[data-nci-research]").count() == 1
        page.evaluate("document.addEventListener('click', e => { if (e.target.closest('a')) e.preventDefault(); })")
        for suffix in (".pdf", ".docx"):
            link = page.locator('a[href="' + study + suffix + '"]').first
            expect(link).to_be_visible()
            link.focus()
            page.keyboard.press("Enter")
        article_docs = [x for x in events() if x["name"] == "research_document_click"]
        assert len(article_docs) == 1, article
        assert set(article_docs[0]["params"]) == {"page_location", "page_path", "page_referrer"}
        assert article_docs[0]["params"]["page_location"] == ORIGIN + article
        assert study not in str(article_docs) and "synthetic" not in str(article_docs)
    check_home_interest(context, events, page, ready)
    # Continue the existing cross-tab withdrawal checks from the library.
    open_page()
    # A preference change in another tab must shut down the original.
    other = context.new_page()
    other.goto(ORIGIN + "/privacy.html", wait_until="domcontentloaded")
    other.wait_for_function("!!window.NCIAnalytics")
    context.add_cookies([{"name":"_ga", "value":"synthetic", "url":ORIGIN + "/"}])
    with page.expect_navigation(wait_until="domcontentloaded"):
        other.evaluate("localStorage.setItem('nci.analytics.v2', JSON.stringify({choice:'decline', until:Date.now()+86400000}))")
    ready()
    assert events() == []
    assert page.evaluate("window['ga-disable-" + ID + "']") is True
    assert not any(c["name"] == "_ga" for c in context.cookies())
    before = len(google_requests)
    page.reload(wait_until="domcontentloaded")
    ready()
    assert events() == [] and len(google_requests) == before
    # On a new affirmative choice, simulate a preference expiring in the open tab.
    settings.click()
    allow.click()
    page.wait_for_function("window.dataLayer && window.dataLayer.some(x => x[0] === 'event')")
    with page.expect_navigation(wait_until="domcontentloaded"):
        page.evaluate("localStorage.setItem('nci.analytics.v2', JSON.stringify({choice:'allow', until:Date.now()-1})); window.dispatchEvent(new Event('focus'))")
    ready()
    expect(allow).to_be_visible()
    assert events() == []
    assert page.evaluate("window['ga-disable-" + ID + "']") is True
    assert any("gtag/js?id=" + ID in x for x in google_requests)
    # All requests were intercepted; no production measurement traffic sent.
    context.close()
    print("PASS", "mobile" if mobile else "desktop", "consent, keyboard, document click, cross-tab withdrawal, cookie cleanup, expiry")

if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            run(browser)
            run(browser, mobile=True)
        finally:
            browser.close()
