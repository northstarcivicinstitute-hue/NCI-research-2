"""Candidate-only UI regression checks. All external requests are blocked."""
from pathlib import Path
from urllib.parse import unquote, urlsplit
import mimetypes
import re
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[2]
ORIGIN = "https://nciresearch.org"
LINKS = ("Work", "Research", "Policy Watch", "Civic Governance Atlas", "About", "Contact", "Support")


def context_for(browser, width=390, javascript=True):
    context = browser.new_context(viewport={"width":width,"height":900},
                                  java_script_enabled=javascript, service_workers="block")
    missing = []
    def intercept(route):
        u = urlsplit(route.request.url)
        if u.hostname != "nciresearch.org":
            route.abort()
            return
        path = (ROOT / unquote(u.path).lstrip("/")).resolve()
        if not path.is_relative_to(ROOT):
            route.fulfill(status=403)
        elif path == ROOT:
            route.fulfill(path=str(ROOT / "index.html"), content_type="text/html")
        elif path.is_file():
            route.fulfill(path=str(path), content_type=mimetypes.guess_type(str(path))[0] or "application/octet-stream")
        else:
            missing.append(u.path)
            route.fulfill(status=404)
    context.route("**/*", intercept)
    if javascript:
        context.add_init_script("localStorage.setItem('nci.analytics.v2', JSON.stringify({choice:'decline',until:Date.now()+86400000}))")
    return context, missing

def open_page(page, path):
    page.goto(ORIGIN + path, wait_until="load")
    page.evaluate("document.fonts.ready")

def in_viewport(locator, width):
    rect = locator.bounding_box()
    assert rect and rect["x"] >= -1 and rect["x"] + rect["width"] <= width + 1, (width, rect)

def check_nav(page, width):
    toggle = page.locator(".nav-toggle")
    nav = page.get_by_role("navigation", name="Primary navigation")
    if width <= 760:
        expect(toggle).to_be_visible()
        expect(nav).to_be_hidden()
        toggle.focus()
        page.keyboard.press("Enter")
        expect(toggle).to_have_attribute("aria-expanded", "true")
        expect(nav).to_be_visible()
    else:
        expect(toggle).to_be_hidden()
        expect(nav).to_be_visible()
    assert nav.get_by_role("link").all_text_contents() == list(LINKS)
    for name in LINKS:
        link = nav.get_by_role("link", name=name, exact=True)
        expect(link).to_be_visible()
        in_viewport(link, width)
        if width <= 760:
            assert link.bounding_box()["height"] >= 44
    in_viewport(page.locator(".brand"), width)
    if width <= 760:
        page.keyboard.press("Tab")
        expect(nav.get_by_role("link", name="Work", exact=True)).to_be_focused()
        page.keyboard.press("Escape")
        expect(toggle).to_be_focused()
        expect(toggle).to_have_attribute("aria-expanded", "false")
        expect(nav).to_be_hidden()
        toggle.click()
        expect(nav).to_be_visible()
        toggle.focus()
        first = nav.get_by_role("link", name="Work", exact=True)
        page.set_viewport_size({"width":761,"height":900})
        expect(toggle).to_have_attribute("aria-expanded", "false")
        expect(toggle).to_be_hidden()
        expect(first).to_be_focused()
        first.focus()
        page.set_viewport_size({"width":width,"height":900})
        expect(nav).to_be_hidden()
        expect(toggle).to_be_focused()
        outside = page.locator("main")
        outside.evaluate("(el) => { el.setAttribute('tabindex','-1'); el.focus(); }")
        page.set_viewport_size({"width":761,"height":900})
        expect(outside).to_be_focused()
        page.set_viewport_size({"width":width,"height":900})
        expect(outside).to_be_focused()
        toggle.click()
        expect(nav).to_be_visible()
        page.locator("main").evaluate("(el) => el.dispatchEvent(new MouseEvent('click',{bubbles:true}))")
        expect(nav).to_be_hidden()

def check_image(page, src):
    img = page.locator('img[src="' + src + '"]')
    expect(img).to_be_visible()
    assert img.evaluate("(el) => el.complete && el.naturalWidth === 1440 && el.naturalHeight === 440")
    assert img.get_attribute("alt")
    assert img.bounding_box()["width"] <= page.viewport_size["width"]

def check_copy(browser):
    context, missing = context_for(browser)
    context.grant_permissions(["clipboard-read","clipboard-write"], origin=ORIGIN)
    page = context.new_page()
    for path, date, author in (("/miui-transition-first-month.html","published December 9, 2026","Northstar Civic Institute"),
                               ("/buy-outcomes-not-technology.html","updated December 20, 2026","Donavan Norman"),
                               ("/youth-sports-gambling-exposure-michigan.html","updated December 16, 2026","Donavan Norman"),
                               ("/federal-college-sports-michigan-s4668.html","updated December 22, 2026","Donavan Norman")):
        open_page(page,path+"?tracking=synthetic#test")
        button = page.get_by_role("button",name="Cite this brief")
        button.focus()
        page.keyboard.press("Enter")
        expect(page.get_by_role("status").filter(has_text="Citation copied")).to_be_visible()
        value = page.evaluate("navigator.clipboard.readText()")
        assert value.startswith(author+".") and date in value, value
        assert value.endswith(ORIGIN+path) and "synthetic" not in value and "#test" not in value
        expect(button).to_be_focused()
        page.evaluate("""() => {
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:()=>Promise.reject(new Error('denied'))}});
            document.execCommand=()=>false;
        }""")
        button.click()
        field=page.get_by_role("textbox",name="Copy text manually")
        expect(field).to_be_visible()
        expect(field).to_be_focused()
        expect(field).to_have_value(value)
        page.get_by_role("button",name="Close manual copy").click()
        expect(field).to_be_hidden()
        expect(button).to_be_focused()
        # Safari does not focus a tapped button; closing must still return to it.
        for name in ("Cite this brief", "Copy link"):
            tapped = page.get_by_role("button",name=name,exact=True)
            tapped.evaluate("(el) => { document.activeElement.blur(); el.click(); }")
            expect(field).to_be_focused()
            page.get_by_role("button",name="Close manual copy").click()
            expect(tapped).to_be_focused()
    # A quoted phrase in a title takes single marks inside the citation's double marks.
    open_page(page,"/archive-stadium-subsidies.html")
    page.evaluate("navigator.clipboard.writeText('')")
    page.get_by_role("button",name="Cite this brief").click()
    expect(page.get_by_role("status").filter(has_text="Citation copied")).to_be_visible()
    value = page.evaluate("navigator.clipboard.readText()")
    assert "“Beyond the ‘Multiplier Effect’: Public Subsidies" in value and '"' not in value, value
    assert "published May 2026" in value, value
    # The suggested citation must carry the same revision date shown at the top of the brief.
    checked = 0
    for path in sorted(ROOT.glob("*.html")):
        if 'id="scholarly-citation"' not in path.read_text(encoding="utf-8"):
            continue
        open_page(page,"/"+path.name)
        updated = page.locator(".meta-row > span").filter(has_text="Updated")
        if updated.count():
            date = updated.inner_text().replace("Updated","").strip()
            assert ("updated "+date).lower() in page.locator("#scholarly-citation").inner_text().lower(), (path.name, date)
            checked += 1
    assert checked >= 6, checked
    assert not missing, missing
    context.close()

CONTRAST = """(el) => {
    const rgb = (c) => c.match(/[\\d.]+/g).map(Number);
    const lum = (c) => { const v = c.slice(0,3).map(x => (x/=255) <= .04045 ? x/12.92 : ((x+.055)/1.055)**2.4);
                         return .2126*v[0] + .7152*v[1] + .0722*v[2]; };
    let box = el, bg;
    do { box = box.parentElement; bg = rgb(getComputedStyle(box).backgroundColor); } while (bg[3] === 0);
    const [hi, lo] = [lum(rgb(getComputedStyle(el).color)), lum(bg)].sort((a,b) => b-a);
    return (hi+.05)/(lo+.05);
}"""

def check_reading(browser):
    for width in (320,390,1280):
        context, missing = context_for(browser,width)
        page = context.new_page()
        for path, selector in (("/miui-transition-first-month.html",".brief-footer-note a"),
                               ("/brief-prediction-markets-risk-ownership.html",".callout--dark a:not(.button)")):
            open_page(page,path)
            links = page.locator(selector)
            assert links.count(), (path, selector)
            for link in links.all():
                ratio = link.evaluate(CONTRAST)
                assert ratio >= 4.5, (path, width, ratio)
            for cite in page.locator("td > .cite").all():
                rect = cite.bounding_box()
                assert rect["width"] >= 24 and rect["height"] >= 24, (path, width, rect)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (path, width)
        assert not missing, missing
        context.close()

MONTHS = "January February March April May June July August September October November December".split()

def check_records(browser):
    """Dates shown in listings, hidden dates and link names must match each brief."""
    context, missing = context_for(browser,1280)
    page = context.new_page()
    pages = [p.name for p in sorted(ROOT.glob("*.html"))
             if 'class="site-header"' in p.read_text(encoding="utf-8")]
    revised = {}
    for name in pages:
        open_page(page,"/"+name)
        # Voice control: the accessible name must contain the visible words.
        bad = page.evaluate(r"""() => {
            const words = (t) => t.toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
            return [...document.querySelectorAll('a[aria-label],button[aria-label]')]
                .filter(e => e.getClientRects().length && !words(e.getAttribute('aria-label')).includes(words(e.innerText)))
                .map(e => e.outerHTML.slice(0,160));
        }""")
        assert not bad, (name, bad)
        assert page.locator('article[role="listitem"]').count() == 0, name
        span = page.locator(".brief-hero .meta-row > span").filter(has_text="Updated")
        if name != "policy-watch.html" and span.count():
            found = re.search(r"Updated\s+([A-Z][a-z]+) (\d+), (\d{4})", span.first.inner_text())
            if not found:
                continue  # A program or method page without a brief's revision date.
            month, day, year = found.groups()
            iso = f"{year}-{MONTHS.index(month)+1:02}-{int(day):02}"
            revised["/"+name] = (iso, f"{month} {int(day)}, {year}", f"{month[:3]}. {int(day)}, {year}")
            modified = page.locator('meta[property="article:modified_time"]')
            if modified.count():
                assert modified.get_attribute("content") == iso, (name, iso)
    assert len(revised) >= 7, revised
    # Listing cards that show a date must show the brief's current one.
    for name, cards in (("index.html","#briefs .brief"), ("directory.html","#institutional-reports-heading ~ .research-card"),
                        ("briefs.html","#study-list tr"), ("briefs.html",".brief-card:has(.status-chip)"),
                        ("civic-governance-atlas.html",".atlas-brief-grid .brief-card")):
        open_page(page,"/"+name)
        checked = 0
        for path, (iso, long, short) in revised.items():
            for card in page.locator(cards).filter(has=page.locator(f'h3 a[href="{path}"], a.card-link[href="{path}"], td > a[href="{path}"]')).all():
                text = card.text_content()
                if "2026" in text:
                    assert long in text or short in text, (name, path, long)
                    checked += 1
        assert checked, (name, cards)
    assert not missing, missing
    context.close()

def main(browser):
    for width in (320,390,760,761,768,1280):
        context, missing = context_for(browser,width)
        page=context.new_page()
        open_page(page,"/")
        check_nav(page,width)
        assert page.locator("main > section").evaluate_all("(els) => els.map(e => e.id)") == [
            "hero", "work", "briefs", "follow-research"]
        expect(page.locator("#hero .go")).to_have_attribute("href", "#briefs")
        expect(page.locator("#atlas a")).to_be_visible()
        expect(page.locator('a[href="/civic-governance-atlas.html"]')).to_have_count(2)
        expect(page.locator("#work .lane")).to_have_count(3)
        assert len(set(page.locator(".lane svg").evaluate_all("(els) => els.map(e => e.innerHTML)"))) == 3
        for target in ("/civic-governance-atlas.html#surveillance",
                       "/civic-governance-atlas.html#data-centers",
                       "/youth-sports-gambling-exposure-michigan.html"):
            expect(page.locator(f'#work .lane h3 a[href="{target}"]')).to_be_visible()
        expect(page.locator('#work a[href="/initiatives.html"]')).to_be_visible()
        expect(page.locator('#work .lane a[href="/next-play.html"]')).to_be_visible()
        expect(page.locator("#briefs .brief h3 a")).to_have_count(3)
        for article in page.locator("#briefs .brief h3 a").all():
            expect(article).to_be_visible()
            assert (ROOT / article.get_attribute("href").lstrip("/")).is_file()
        expect(page.locator('#follow-research a.go[href^="mailto:info@nciresearch.org?"]')).to_be_visible()
        for name in ("DM Sans","Source Serif 4"):
            assert page.evaluate("""name => [...document.fonts].some(f=>f.family.replace(/['"]/g,'')===name && f.status==='loaded')""",name),name
        expect(page.locator("#hero svg.compass")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),width
        # Programs left the homepage; every one must stay reachable from All programs.
        open_page(page,"/initiatives.html")
        for child in ("buildready","growready","next-play","film-room"):
            expect(page.locator(f'main a[href="/{child}.html"]').first).to_be_visible()
        open_page(page,"/briefs.html")
        check_nav(page, width)
        expect(page.locator("h1")).to_have_text("Research")
        search = page.locator("#study-filter")
        rows = page.locator("#study-list tr")
        total = rows.count()
        assert total >= 21
        scope = page.locator("#study-scope")
        scope.select_option("archive")
        expect(page.locator("#study-list tr:visible")).to_have_count(11)
        search.fill("trainer gap")
        expect(page.locator("#study-list tr:visible")).to_have_count(1)
        trainer = page.locator("#study-list tr:visible")
        expect(trainer.locator("td:nth-child(2) > a")).to_have_attribute("href", "/athletic-trainer-gap-2026-05.pdf")
        expect(trainer.locator("a")).to_have_count(2)
        expect(trainer.locator(".record-credit a")).to_have_attribute("href", "#attribution-note")
        page.locator("#study-clear").click()
        expect(search).to_be_focused()
        expect(scope).to_have_value("all")
        page.select_option("#study-year", "2026")
        page.select_option("#study-author", "other")
        expect(page.locator('#study-author option[value="other"]')).to_have_text("Authorship not verified")
        expect(page.locator("#study-list tr:visible")).to_have_count(6)
        expect(page.locator('#study-list tr:visible[data-authors="other"]')).to_have_count(6)
        disclosure_links = page.locator('#study-list tr:visible .record-credit a[href="#attribution-note"]')
        expect(disclosure_links).to_have_count(6)
        disclosure_links.first.click()
        assert page.url.endswith("#attribution-note")
        expect(page.locator("#attribution-note")).to_be_visible()
        page.select_option("#study-topic", "Health")
        expect(page.locator("#study-list tr:visible")).to_have_count(1)
        expect(page.locator("#study-list tr:visible")).to_contain_text("Athletic Trainer Gap")
        scope.select_option("current")
        expect(page.locator("#study-count")).to_contain_text("No matches")
        page.locator("#study-clear").click()
        search.fill("buy outcomes")
        expect(page.locator("#study-list tr:visible")).to_have_count(1)
        page.locator("#study-list tr:visible summary").click()
        expect(page.locator('#study-list a[href="/buy-outcomes-not-technology-2026-12-13.docx"]')).to_be_visible()
        search.fill("no-match-for-this-query")
        expect(page.locator("#study-count")).to_contain_text("No matches")
        search.fill("")
        expect(page.locator("#study-list tr:visible")).to_have_count(total)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        expect(page.locator(".record-credit a[href$='#scholarly-citation']")).to_have_count(7)
        if width in (390,1280):
            open_page(page,"/directory.html")
            page.locator("#donavan-norman .profile-work a[href$='#author-norman']").click()
            expect(page.locator("#study-author")).to_have_value("norman")
            expect(page.locator("#study-list tr:visible")).to_have_count(7)
            for path in ("/", "/policy-watch.html"):
                open_page(page, path)
                expect(page.locator('a[href^="mailto:info@nciresearch.org?subject=Subscribe%20to"]')).to_have_count(1)
                expect(page.locator('a[href^="mailto:info@nciresearch.org?subject=Unsubscribe"]')).to_have_count(1)
        open_page(page,"/michigan-sports-opportunity.html")
        check_nav(page,width)
        check_image(page,"/nci-community-athletics-illustration.svg")
        if width in (390,768):
            for path in ("/about.html","/directory.html"):
                open_page(page,path)
                check_nav(page,width)
                if path == "/directory.html":
                    directory = page.locator("main").inner_text()
                    assert all(name in directory for name in ("Donavan Norman","Julie Bark","Karen Brodnex","Angelo Kapp","Seneca Bryant"))
                    assert "julieb@nciresearch.org" not in page.content().lower()
        assert not missing,missing
        context.close()
        print(f"PASS branding, navigation, fonts and images at {width}px")
    context,missing=context_for(browser,320,javascript=False)
    page=context.new_page()
    page.goto(ORIGIN+"/",wait_until="load")
    nav=page.get_by_role("navigation",name="Primary navigation")
    for name in LINKS:
        link=nav.get_by_role("link",name=name,exact=True)
        expect(link).to_be_visible()
        in_viewport(link,320)
    page.goto(ORIGIN+"/briefs.html",wait_until="load")
    expect(page.locator("#study-filter")).to_be_hidden()
    assert page.locator("#study-list tr:visible").count() >= 21
    assert not missing,missing
    context.close()
    check_copy(browser)
    check_reading(browser)
    check_records(browser)
    print("PASS listing dates, hidden dates and link names match each brief")
    print("PASS dark-panel link contrast and table citation touch targets")
    print("PASS no-JS navigation, native clipboard, citation dates, clean URLs and manual fallback")

if __name__=="__main__":
    with sync_playwright() as p:
        browser=p.chromium.launch()
        try:
            main(browser)
        finally:
            browser.close()
