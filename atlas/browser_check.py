#!/usr/bin/env python3
"""Exercise the published layout from a clean Chromium context. Requires Python Playwright."""

import argparse
import re
from urllib.parse import urljoin, urlsplit
from urllib.request import urlopen

from playwright.sync_api import Error as BrowserError, expect, sync_playwright


ATLAS_NAME = "Atlas / Knowledge Graph"
ATLAS_PATH = "results/atlas/index.html"
REPLAY_ANCHOR = "historical-replay-and-measurement-boundaries"


def visible_link(page, name):
    return page.get_by_role("link", name=name, exact=True)


def keyboard_to(page, target):
    """Tab from the current document focus, including visible header navigation."""
    for _ in range(100):
        if target.evaluate("(element) => document.activeElement === element"):
            return
        page.keyboard.press("Tab")
    raise AssertionError(f"Keyboard could not reach {target}")


def check_homepage(page, base, width):
    response = page.goto(base)
    assert response and response.ok, f"Homepage failed: {base}"
    entry = visible_link(page, ATLAS_NAME)
    expect(entry).to_be_visible()
    assert urljoin(page.url, entry.get_attribute("href")) == urljoin(base, ATLAS_PATH)
    entry_box = entry.bounding_box()
    assert 0 <= entry_box["y"] < 140 and entry_box["x"] + entry_box["width"] <= width + 1
    menu = page.locator(".menutog")
    nav = page.locator("#site-nav")
    if width >= 1000:
        header = page.locator(".topbar .inner").bounding_box()
        gap = (header["x"] + header["width"]) - (entry_box["x"] + entry_box["width"])
        assert 0 <= gap <= 32, f"Entry has {gap}px to the right edge of the header"
        assert entry_box["y"] < nav.bounding_box()["y"]
    else:
        expect(menu).to_be_visible()
        expect(nav).to_be_hidden()
        menu.focus()
        menu.press("Enter")
        expect(nav).to_be_visible()
        expect(page.locator('#site-nav a[href="applied-benchmarks.html"]')).to_be_visible()
        page.keyboard.press("Escape")
        expect(nav).to_be_hidden()
        expect(menu).to_be_focused()
    keyboard_to(page, entry)
    entry.press("Enter")
    page.wait_for_url(urljoin(base, ATLAS_PATH))
    expect(page.locator("#atlas-graph")).to_be_visible()


def check_implementation_source(page, entry):
    evidence = entry.locator('a[href*="/cm_token.py#L"]').first
    address = evidence.get_attribute("href")
    assert re.fullmatch(r"https://github\.com/Relative0/Correspondence_Matrices/blob/[0-9a-f]{40}/cm_token\.py#L[0-9]+(-L[0-9]+)?", address)
    try:
        with page.expect_navigation(wait_until="domcontentloaded", timeout=18000) as navigation:
            evidence.click(timeout=18000, no_wait_after=True)
        response = navigation.value
        if response and response.ok and page.url == address:
            print("Opened signed-out implementation source:", address)
            return
        reason = f"HTTP {response.status}" if response else "No document response"
    except BrowserError as error:
        reason = str(error).splitlines()[0]
    with urlopen(address, timeout=18) as response:
        assert response.status == 200, f"Pinned source returned {response.status}"
        assert b"4-bit token representation" in response.read(), "GitHub response did not contain the cited file"
    print(f"Implementation source contained the expected passage and returned HTTP 200 anonymously. Browser result: {reason}. {address}")


def check_filters_and_history(page, external):
    search = page.get_by_role("searchbox", name="Search entries")
    picker = page.locator("#atlas-picker")
    reset = page.get_by_role("button", name="Clear filters")
    search.fill("cm_token_value")
    expect(picker).to_have_value("operator-token")
    search.fill("zzzz-no-such-atlas-entry")
    expect(page.get_by_role("status")).to_contain_text("No entries match")
    expect(page.locator("#atlas-panel")).to_be_hidden()
    reset.click()
    expect(search).to_be_focused()
    page.locator("#atlas-type").select_option("Implementation")
    page.locator("#atlas-group").select_option("Implementation")
    assert "operator-token" in picker.locator("option").evaluate_all("(items) => items.map(x => x.value)")
    page.locator("#atlas-group").select_option("Foundations")
    assert picker.locator('option[value="operator-token"]').count() == 0
    reset.click()
    picker.select_option("operator-token")
    picker.select_option("correspondence-matrix")
    expect(page).to_have_url(re.compile(r"#graph-correspondence-matrix$"))
    assert page.locator(".atlas-peer").count() <= 4
    assert page.locator(".atlas-edge-list > li").count() > page.locator(".atlas-peer").count()
    # Follow an incoming relationship using its ordinary text/list link.
    relation = page.locator('.atlas-edge-list .atlas-relation a[href="#graph-operator-token"]').first
    relation.focus()
    relation.press("Enter")
    expect(page.locator("#graph-operator-token")).to_be_focused()
    expect(picker).to_have_value("operator-token")
    page.go_back()
    expect(picker).to_have_value("correspondence-matrix")
    page.go_forward()
    expect(picker).to_have_value("operator-token")
    page.locator(".atlas-detail-links").get_by_role("link", name="Read Atlas entry").click()
    expect(page).to_have_url(re.compile("#entry-operator-token$"))
    entry = page.locator("#entry-operator-token")
    expect(entry).to_be_in_viewport()
    assert entry.locator('a[href*="/cm_token.py#L"]').count() > 0, "Missing line-pinned implementation"
    if external:
        atlas_entry_url = page.url
        check_implementation_source(page, entry)
        page.goto(atlas_entry_url)
        page.goto(atlas_entry_url.split("#")[0] + "#graph-operator-token")
    else:
        page.go_back()
    expect(picker).to_have_value("operator-token")
    # Reload the fragment as an independent visitor would.
    page.reload()
    expect(picker).to_have_value("operator-token")
    expect(page.locator("#graph-operator-token")).to_be_in_viewport()


def check_results(page, base):
    picker = page.locator("#atlas-picker")
    picker.select_option("deferred-routing")
    expect(page.locator("#atlas-summary")).to_contain_text("45")
    expect(page.locator("#atlas-summary")).to_contain_text("96")
    picker.select_option("packed-crossover")
    page.locator(".atlas-detail-links").get_by_role("link", name="Read Atlas entry").click()
    expect(page.locator("#entry-packed-crossover")).to_contain_text("preservation gap")
    picker.select_option("kernel-replay")
    target = page.locator('.atlas-edge-sources a[href$="#' + REPLAY_ANCHOR + '"]').first
    target.click()
    expect(page).to_have_url(urljoin(base, "results/2026-12-29/cm-performance/index.html#" + REPLAY_ANCHOR))
    expect(page.locator("#" + REPLAY_ANCHOR)).to_be_in_viewport()
    page.goto(base)
    menu = page.locator(".menutog")
    if menu.is_visible():
        menu.click()
    page.locator('#site-nav a[href="applied-benchmarks.html"]').click()
    expect(page).to_have_url(urljoin(base, "applied-benchmarks.html"))
    expect(page.get_by_role("heading", level=1).first).to_be_visible()
    expect(page.locator("#cm-performance")).to_be_attached()


def open_reading_path(page, key):
    target = "#entry-" + key
    page.locator('.atlas-paths a[href="' + target + '"]').click()
    expect(page).to_have_url(re.compile(re.escape(target) + "$"))
    entry = page.locator(target)
    expect(entry).to_be_in_viewport()
    return entry


def check_published_file(page, anchor, marker):
    """Click the actual citation and inspect the signed-out HTTP file behind it."""
    address = urljoin(page.url, anchor.get_attribute("href"))
    resource = address.split("#", 1)[0]
    with page.expect_response(lambda response: response.url.split("#", 1)[0] == resource) as reply:
        anchor.click(no_wait_after=True)
    assert reply.value.ok, (resource, reply.value.status)
    page.wait_for_url(address, wait_until="commit")
    # Headless browsers can hand PDFs and Markdown to their download handler.
    with urlopen(resource, timeout=20) as response:
        assert response.status == 200 and marker in response.read(), f"Unexpected source at {resource}"
    return address


def check_source_editions(page):
    page.locator('#about a[href="sources.html"]').click()
    expect(page.get_by_role("heading", name="Source editions and duplicate files")).to_be_visible()
    expect(page.get_by_role("heading", name="Related editions and evidence")).to_be_visible()
    group = page.locator("details.atlas-entry").filter(
        has=page.locator("summary", has_text=re.compile(r"^cmbench/backends/bitset_engine\.py \("))
    )
    disclosure = group.locator("summary")
    disclosure.focus()
    disclosure.press("Enter")
    expect(group.locator("p a")).to_have_text("cmbench/backends/bitset_engine.py")
    copies = group.locator("ul li a")
    assert copies.count() > 0
    expect(copies.first).to_be_visible()
    for href in group.locator("a").evaluate_all("(links) => links.map(a => a.href)"):
        assert re.search(r"/blob/[0-9a-f]{40}/", href)
    visible_link(page, "Back to Atlas coverage").click()
    expect(page.locator("#about")).to_be_in_viewport()


def check_second_edition(page, base):
    atlas = urljoin(base, ATLAS_PATH)
    lab = open_reading_path(page, "bra-ket-rendering-lab")
    command = lab.locator("pre.atlas-command code")
    expect(command).to_have_text("python cm_render.py --basis x_first --semiring bool -o cm-example.html")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    paper = open_reading_path(page, "compiler-contract-revision")
    pdf = paper.locator('a[href^="../../"][href$="Operator_Level_CM_Compiler_Revised_Draft.pdf#page=1"]').first
    assert check_published_file(page, pdf, b"%PDF-").endswith("#page=1")
    page.goto(atlas)
    audit = open_reading_path(page, "p13-timing-audit")
    expect(audit).to_contain_text("1.016459")
    expect(audit).to_contain_text("1.052094")
    expect(audit).to_contain_text("missed the frozen improvement gate")
    assert audit.locator('a[href$="statistics_audit.md#L25-L41"]').count()
    source = audit.locator('a[href^="../../"][href$="statistics_audit.md"]').first
    check_published_file(page, source, b"1.052094")
    page.goto(atlas + "#graph-p13-timing-audit")
    expect(page.locator("#atlas-picker")).to_have_value("p13-timing-audit")
    expect(page.locator("#atlas-summary")).to_contain_text("missed the frozen improvement gate")
    check_source_editions(page)


def check_without_js(browser, base):
    context = browser.new_context(java_script_enabled=False, viewport={"width": 390, "height": 844})
    page = context.new_page()
    page.goto(base)
    visible_link(page, ATLAS_NAME).click()
    expect(page).to_have_url(urljoin(base, ATLAS_PATH))
    expect(page.locator("#atlas-graph")).to_be_hidden()
    lab = open_reading_path(page, "bra-ket-rendering-lab")
    expect(lab.locator("pre.atlas-command code")).to_contain_text("python cm_render.py")
    check_source_editions(page)
    entry = page.locator("#entry-packed-crossover")
    expect(entry).to_contain_text("preservation gap")
    assert entry.locator("a[href]").count() >= 1
    page.goto(urljoin(base, ATLAS_PATH + "#entry-correspondence-matrix"))
    concept = page.locator("#entry-correspondence-matrix")
    disclosure = concept.locator("details summary")
    disclosure.focus()
    disclosure.press("Enter")
    concept.locator('details a[href="#entry-operator-token"]').first.click()
    expect(page.locator("#entry-operator-token")).to_be_in_viewport()
    assert page.locator('#entry-operator-token a[href*="/cm_token.py#L"]').count() > 0
    context.close()


def run(browser, base, external=False):
    for width, height in [(1280, 820), (390, 844), (320, 700)]:
        context = browser.new_context(viewport={"width": width, "height": height})
        page = context.new_page()
        page.set_default_timeout(8000)
        errors = []
        third_party_assets = []
        site_origin = urlsplit(base).netloc

        def record_request(request):
            if (ATLAS_PATH in request.frame.url and request.resource_type != "document"
                    and urlsplit(request.url).netloc not in {"", site_origin}):
                third_party_assets.append(request.url)

        page.on("request", record_request)
        page.on("pageerror", lambda error: errors.append(str(error)))
        check_homepage(page, base, width)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "Atlas horizontal overflow"
        check_second_edition(page, base)
        check_filters_and_history(page, external and width == 1280)
        check_results(page, base)
        assert not errors, errors
        assert not third_party_assets, third_party_assets
        print(f"{width}px passed: homepage, graph controls, keyboard, history, claims, reading paths, PDF, source editions, original navigation")
        context.close()
    check_without_js(browser, base)
    print("JavaScript disabled: homepage entry, reading path, citations and deep link passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True, help="Homepage URL, including the Pages project subpath")
    parser.add_argument("--chromium", help="Path to Chromium; defaults to Playwright's browser")
    parser.add_argument("--check-external", action="store_true", help="Open the exact pinned GitHub source in the signed-out desktop pass")
    args = parser.parse_args()
    address = urlsplit(args.base_url)
    if address.scheme not in {"http", "https"} or address.query or address.fragment:
        parser.error("--base-url must be an HTTP(S) site directory")
    with sync_playwright() as playwright:
        chromium = playwright.chromium.launch(executable_path=args.chromium)
        run(chromium, args.base_url.rstrip("/") + "/", args.check_external)
        chromium.close()
