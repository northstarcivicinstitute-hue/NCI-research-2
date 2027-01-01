"""Candidate-only UI regression checks. All external requests are blocked."""
from pathlib import Path
from urllib.parse import unquote, urlsplit
import json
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
    for path, date, author in (("/miui-transition-first-month.html","updated December 27, 2026","NCI Research Division"),
                               ("/buy-outcomes-not-technology.html","updated December 27, 2026","NCI Research Division"),
                               ("/youth-sports-gambling-exposure-michigan.html","updated December 27, 2026","NCI Research Division"),
                               ("/federal-college-sports-michigan-s4668.html","updated December 27, 2026","NCI Research Division")):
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
            as_table = page.get_by_role("button",name="Show as a table")
            while as_table.count(): as_table.first.click()
            for cite in page.locator("td > .cite").all():
                rect = cite.bounding_box()
                assert rect["width"] >= 24 and rect["height"] >= 24, (path, width, rect)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (path, width)
        assert not missing, missing
        context.close()

def check_tools(browser):
    """Source previews, phone tables, table filter, score sheet and links into collapsed sections."""
    briefs = [p.name for p in sorted(ROOT.glob("*.html"))
              if 'class="brief-body' in p.read_text(encoding="utf-8")]
    assert len(briefs) >= 14, briefs
    for width in (320,390,1280):
        context, missing = context_for(browser,width)
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        for name in briefs:
            open_page(page,"/"+name)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (name,width)
            if width < 681:
                bad = page.evaluate("""() => [...document.querySelectorAll('.table-stack tbody th, .table-stack tbody td')]
                  .filter(c => c.scrollWidth > c.clientWidth + 1 || c.getBoundingClientRect().right > innerWidth + 1)
                  .map(c => c.textContent.slice(0,60))""")
                assert not bad, (name,width,bad)
                for head in page.locator(".table-stack tbody th").all():
                    ratio = head.evaluate(CONTRAST)
                    assert ratio >= 4.5, (name,width,head.inner_text(),ratio)
            links = page.locator('.brief-body a[href^="#s"]').filter(has_text=re.compile(r"^\[?\d"))
            if width == 390:
                # Every numbered source link must point at a listed reference.
                assert page.evaluate("""() => [...document.querySelectorAll('.brief-body a[href^="#s"]')]
                  .filter(a => /^\\[?\\d/.test(a.textContent.trim()))
                  .every(a => document.querySelector('li' + a.getAttribute('href')))"""), name
            if not links.count():
                continue
            first = links.first
            source = page.locator(first.get_attribute("href")).inner_text().strip()
            first.click()
            dialog = page.locator(".cite-pop")
            expect(dialog).to_be_visible(); expect(dialog).to_be_focused()
            assert " ".join(source.split())[:40] in " ".join(dialog.inner_text().split()), (name,source)
            assert page.evaluate("new Set([...document.querySelectorAll('[id]')].map(e=>e.id)).size === document.querySelectorAll('[id]').length"), name
            page.keyboard.press("Escape")
            expect(dialog).to_have_count(0); expect(first).to_be_focused()
        assert not errors, errors
        assert not missing, missing
        context.close()
    context, missing = context_for(browser,390)
    page = context.new_page()
    open_page(page,"/surveillance-pricing-michigan.html")
    rows = page.locator("#companies tbody tr")
    page.locator("#companies").get_by_label("Find in this table").fill("airfare-not-present")
    expect(page.locator("#companies tbody tr:visible")).to_have_count(0)
    page.locator("#companies").get_by_label("Find in this table").fill("kroger")
    expect(page.locator("#companies tbody tr:visible")).to_have_count(1)
    page.locator("#companies").get_by_label("Find in this table").fill("")
    expect(page.locator("#companies tbody tr:visible")).to_have_count(rows.count())
    open_page(page,"/buy-outcomes-not-technology.html")
    page.get_by_role("button",name="Try the scorecard").click()
    fields = page.locator(".score-input input"); gates = page.locator(".score-gates input")
    expect(fields).to_have_count(10); expect(gates).to_have_count(4); expect(gates.first).to_be_focused()
    expect(page.get_by_role("img",name=re.compile("Compass chart"))).to_be_visible()
    fields.nth(0).fill("12"); fields.nth(1).fill("99"); fields.nth(2).fill("8")
    expect(page.locator(".score-total strong")).to_have_text("No total yet: all four gates must pass first.")
    for gate in gates.all(): gate.check()
    expect(page.locator(".score-total strong")).to_have_text("Total: 20 of 100 (2 of 10 categories scored)")
    assert [bool(n.get_attribute("points")) for n in page.locator(".rose__score").all()] == [True,False,True]+[False]*7
    for path in ("miui-transition-first-month","nfa-short-barreled-firearms-michigan","beyond-the-alert-gunshot-detection","youth-sports-gambling-exposure-michigan",
                 "brief-prediction-markets-risk-ownership","surveillance-pricing-michigan"):
        open_page(page,f"/{path}.html")
        wraps = page.locator(".viz-compass"); expect(page.locator(".compass")).to_have_count(wraps.count())
        assert wraps.count() == (2 if path == "brief-prediction-markets-risk-ownership" else 1), path
        for k in range(wraps.count()):
            compass = page.locator(".compass").nth(k); table = wraps.nth(k).locator("tbody tr")
            expect(compass.get_by_role("radio")).to_have_count(table.count())
            expect(table.first).to_be_hidden()
            compass.get_by_role("radio").last.check()
            shown = " ".join(compass.locator(".compass__panel").inner_text().split())
            for cell in table.last.locator("td").all(): assert re.sub(r"^\d+\. ",""," ".join(cell.text_content().split()))[:60] in shown, (path, shown)
            page.locator(".compass-swap").nth(k).click()
            expect(table.first).to_be_visible(); expect(compass).to_be_hidden()
    for path in sorted(p.name for p in ROOT.glob("archive-*.html")):
        open_page(page,"/"+path); compass = page.locator(".compass")
        compass.get_by_role("radio").nth(1).check()
        target = compass.get_by_role("link",name="Read this section").get_attribute("href")
        expect(page.locator(target)).to_have_count(1)
    open_page(page,"/federal-college-sports-michigan-s4668.html")
    limit = page.get_by_label("Move the limit and recount"); answer = page.locator(".limit-tool output")
    picks = page.locator(".matrix-pick")
    for group, said, off in (("U-M, Michigan State","all 11 rules would apply",44),("Division II","4 of these 11 rules would apply, 3 in part and 4 would not",44),("All schools","Pick a group",0)):
        picks.get_by_role("radio",name=group,exact=True).check()
        expect(picks.get_by_role("status")).to_contain_text(said)
        expect(page.locator(".nf-matrix tbody td.is-off")).to_have_count(off)
    guide = page.locator("#figure-7")
    guide.get_by_role("radio",name=re.compile("Hiring an agent")).check()
    expect(guide.locator(".compass__panel")).to_contain_text("Michigan law protects your right to one.")
    guide.get_by_role("button",name="Show as a table").click()
    expect(guide.locator("tbody tr").first).to_be_visible()
    for value, over in (("20",7),("35",6),("50",5),("55",2),("75",1),("80",0)):
        limit.fill(value); expect(answer).to_contain_text(f"At {value} percent, {over} of 7 programs")
    open_page(page,"/brief-prediction-markets-risk-ownership.html")
    share = page.get_by_label("Share of the audience expected to be under 21"); tester = page.locator(".ad-test")
    for value, within in (("25",3),("26",2),("27",1),("30",1),("31",0)):
        share.fill(value); expect(tester.get_by_role("status")).to_contain_text(f"At {value}%, this audience would be within {within} of 3 limits")
    exact = page.get_by_label("Or type an exact percent, 0 to 60"); said = tester.get_by_role("status")
    aga = tester.locator(".price-demo__card",has_text="American Gaming Association code").locator(".ad-test__verdict")
    # The AGA limit is 26.4%, inclusive. Both controls must agree on either side of it.
    for control, other in ((share,exact),(exact,share)):
        for value, within, verdict in (("26.3",2,"Within the limit"),("26.4",2,"Within the limit"),("26.5",1,"Over the limit"),
                                       ("25",3,"Within the limit"),("25.1",2,"Within the limit"),("30",1,"Over the limit"),("30.1",0,"Over the limit")):
            control.fill(value); expect(aga).to_have_text(verdict); expect(other).to_have_value(value)
            expect(said).to_contain_text(f"At {value}%, this audience would be within {within} of 3 limits")
            expect(share).to_have_attribute("aria-valuetext",f"{value} percent")
    share.fill("26.4"); share.press("ArrowRight"); expect(exact).to_have_value("26.5"); expect(aga).to_have_text("Over the limit")
    share.press("ArrowLeft"); expect(exact).to_have_value("26.4"); expect(aga).to_have_text("Within the limit")
    for bad in ("26.44","60.1","-1",""):
        exact.fill(bad); expect(said).to_have_text("Enter a percent from 0 to 60, with no more than one decimal place.")
        expect(exact).to_have_attribute("aria-invalid","true"); expect(aga).to_have_text("No result")
    exact.fill("26.4"); expect(exact).to_have_attribute("aria-invalid","false"); expect(aga).to_have_text("Within the limit")
    thread = page.locator(".topic-filter"); events = page.locator("#status .viz-timeline tbody tr:visible")
    every = events.count()
    for topic in ("Michigan","Federal courts","CFTC"):
        thread.get_by_role("radio",name=topic).check(); kept = events.count()
        assert 0 < kept < every, (topic, kept); expect(thread.get_by_role("status")).to_have_text(f"{kept} of {every} events")
    thread.get_by_role("radio",name="Everything").check(); assert events.count() == every
    open_page(page,"/surveillance-pricing-michigan.html")
    demo = page.locator(".price-demo")
    expect(demo).to_contain_text("Made-up prices")
    for choice, prices in (("Dynamic pricing",["$5.00","$5.00"]),("Personalized pricing",["$3.50","$4.50"]),("Personalized ads",["$4.00","$4.00"])):
        demo.get_by_role("radio",name=choice).check()
        assert demo.locator(".price-demo__price").all_inner_texts() == prices, choice
    page.goto("about:blank")
    page.goto(ORIGIN+"/civic-governance-atlas.html#roseville-alpr-alert-evidence",wait_until="load")
    expect(page.locator("#roseville-alpr-alert-evidence")).to_be_visible()
    assert not missing, missing
    context.close()
    # Tablets and small laptops: no brief table may be cut off at its right edge.
    context, _ = context_for(browser,1000)
    page = context.new_page()
    for name in briefs:
        open_page(page,"/"+name)
        for width in (768,1000,1180):
            page.set_viewport_size({"width":width,"height":900})
            cut = page.evaluate("[...document.querySelectorAll('main .table-stack')].filter(e => e.scrollWidth > e.clientWidth + 1).length")
            assert not cut, (name,width,cut)
    context.close()

MONTHS = "January February March April May June July August September October November December".split()

READABLE = r"""() => {
    // Every visible text node: contrast against the nearest painted background.
    const rgb = c => { const m = c.match(/[\d.]+/g).map(Number); return [m[0],m[1],m[2],m[3] ?? 1]; };
    const lum = c => { const v = c.slice(0,3).map(x => (x /= 255) <= .03928 ? x/12.92 : ((x+.055)/1.055)**2.4); return .2126*v[0]+.7152*v[1]+.0722*v[2]; };
    const over = (t,b) => [0,1,2].map(i => t[i]*t[3] + b[i]*(1-t[3])).concat(1);
    const behind = el => {
        const stack = [];
        for (let e = el; e; e = e.parentElement) {
            const s = getComputedStyle(e), g = (s.backgroundImage.match(/rgba?\([^)]*\)/g) || []).map(rgb).filter(c => c[3] > .9);
            if (g.length) { stack.push(g[0]); break; }
            const c = rgb(s.backgroundColor);
            if (c[3]) stack.push(c);
            if (c[3] >= 1) break;
        }
        return stack.reverse().reduce((b,c) => over(c,b), [255,255,255,1]);
    };
    const bad = [], walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (walk.nextNode()) {
        const el = walk.currentNode.parentElement, word = walk.currentNode.data.trim();
        if (!word || el.closest('svg,script,style,noscript') || !el.checkVisibility({opacityProperty:true,visibilityProperty:true})) continue;
        const box = el.getBoundingClientRect(), s = getComputedStyle(el);
        if (box.width < 3 || box.height < 3) continue;
        const b = behind(el), [hi,lo] = [lum(over(rgb(s.color),b)), lum(b)].sort((x,y) => y-x), size = parseFloat(s.fontSize);
        const need = size >= 24 || (size >= 18.6 && s.fontWeight >= 700) ? 3 : 4.5;
        if ((hi+.05)/(lo+.05) < need - .02) bad.push([word.slice(0,40), +((hi+.05)/(lo+.05)).toFixed(2)]);
    }
    return bad;
}"""

def check_themes(browser):
    """Light and dark mode, phone and tablet: readable text, no sideways scrolling, light print."""
    pages = ["/","/briefs.html","/policy-watch.html","/civic-governance-atlas.html","/contact.html","/privacy.html","/support.html"]
    pages += ["/"+p["path"] for p in json.loads((ROOT/".github/scholar-publications.json").read_text())["publications"]]
    for scheme, width in (("dark",390),("dark",820),("light",820)):
        context, missing = context_for(browser,width)
        page = context.new_page(); page.emulate_media(color_scheme=scheme)
        for path in pages:
            open_page(page,path)
            paper = page.evaluate("getComputedStyle(document.body).backgroundColor")
            assert (sum(map(int,re.findall(r"\d+",paper)[:3])) < 150) == (scheme == "dark"), (path, scheme, paper)
            bad = page.evaluate(READABLE)
            assert not bad, (path, scheme, width, bad[:5])
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (path, scheme, width)
        # Dark mode must not reach paper: printed colors match in both schemes.
        look = "[...document.querySelectorAll('body,main,main p,main h2,main table,main td,main a')].map(e => getComputedStyle(e).color + getComputedStyle(e).backgroundColor).join()"
        printed = []
        for ink in ("light","dark"):
            page.emulate_media(color_scheme=ink,media="print"); printed.append(page.evaluate(look))
        assert printed[0] == printed[1], "dark mode must not reach paper"
        assert not missing, missing
        context.close()

def check_dark_focus(browser):
    """Explorer choices keep a light keyboard focus ring on their navy panel in dark mode."""
    context, missing = context_for(browser)
    page = context.new_page(); page.emulate_media(color_scheme="dark")
    for path, picks in (("/brief-prediction-markets-risk-ownership.html",".compass__picks"),("/surveillance-pricing-michigan.html",".price-demo__picks")):
        open_page(page,path)
        page.locator(picks).first.get_by_role("radio").first.focus(); page.keyboard.press("ArrowRight")
        expect(page.locator(picks+" label:has(input:focus)")).to_have_css("outline-color","rgb(255, 255, 255)")
    assert not missing, missing
    context.close()

def check_theme_button(browser):
    """The light/dark button overrides the device, is remembered, and hands control back."""
    paper = lambda page: sum(map(int,re.findall(r"\d+",page.evaluate("getComputedStyle(document.body).backgroundColor"))[:3])) < 150
    for device in ("light","dark"):
        context, missing = context_for(browser,390)
        page = context.new_page(); page.emulate_media(color_scheme=device)
        other = "dark" if device == "light" else "light"
        open_page(page,"/briefs.html"); button = page.locator(".theme-toggle")
        expect(button).to_have_accessible_name(f"Switch to {other} mode")
        assert paper(page) == (device == "dark")
        button.click()
        assert paper(page) == (other == "dark"); expect(button).to_have_accessible_name(f"Switch to {device} mode")
        for path in ("/","/surveillance-pricing-michigan.html"):
            open_page(page,path); assert paper(page) == (other == "dark"), path
            assert not page.evaluate(READABLE), path
        look = "getComputedStyle(document.body).color + getComputedStyle(document.body).backgroundColor"
        page.emulate_media(color_scheme=device,media="print"); ink = page.evaluate(look)
        page.emulate_media(color_scheme=device,media="screen"); page.locator(".theme-toggle").click()
        assert page.evaluate("localStorage.getItem('nci.theme')") is None
        page.emulate_media(color_scheme="light",media="print"); assert ink == page.evaluate(look), "print stays light"
        page.emulate_media(color_scheme=other,media="screen"); assert paper(page) == (other == "dark"), "follows the device again"
        assert not missing, missing
        context.close()
    context, _ = context_for(browser,768); page = context.new_page(); open_page(page,"/briefs.html")
    assert page.evaluate("new Set([...document.querySelectorAll('.nav a')].map(a => Math.round(a.getBoundingClientRect().top + a.offsetHeight / 2))).size") == 1, "menu wraps on small tablets"
    context.close()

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
        expect(page.locator("#atlas h3 a")).to_be_visible()
        expect(page.locator('a[href="/civic-governance-atlas.html"]')).to_have_count(3)  # menu, What we study, footer
        expect(page.locator("#work .lane")).to_have_count(3)
        assert len(set(page.locator(".lane svg").evaluate_all("(els) => els.map(e => e.innerHTML)"))) == 3
        for target in ("/civic-governance-atlas.html#surveillance",
                       "/youth-sports-gambling-exposure-michigan.html",
                       "/initiatives.html#algorithms"):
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
        scope.select_option("all")
        # Everyday words find a study even when its title does not use them.
        for word, href in (("gunshot","/beyond-the-alert-gunshot-detection.html"),("ShotSpotter","/beyond-the-alert-gunshot-detection.html"),("S4668","/federal-college-sports-michigan-s4668.html"),("dynamic pricing","/surveillance-pricing-michigan.html"),("unemployment","/miui-transition-first-month.html")):
            search.fill(word)
            expect(page.locator(f'#study-list tr:visible td:nth-child(2) > a[href="{href}"]')).to_have_count(1)
        scope.select_option("archive")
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
            page.locator("#donavan-norman .profile-work a[href$='#author-division']").click()
            expect(page.locator("#study-author")).to_have_value("division")
            expect(page.locator("#study-list tr:visible")).to_have_count(8)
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
    check_themes(browser)
    check_dark_focus(browser)
    check_theme_button(browser)
    check_tools(browser)
    print("PASS source previews, phone tables, table filter, score sheet and collapsed-section links")
    print("PASS light and dark mode text contrast on phone and tablet")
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
