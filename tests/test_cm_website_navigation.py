"""Filesystem/HTML navigation checks; explicitly not browser interaction tests."""

import re
import unittest
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "deliverables_n22_24/master_explainer_2026_08_03"
PAGES = ("index.html", "layperson.html", "investor.html", "expert.html", "usecases.html", "feature-model-evidence.html", "learning-neural-evidence.html", "data-downloads.html", "latest-results.html", "findings.html")


class Document(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.path = path
        self.ids = []
        self.links = []
        self.images = []
        self.headings = []
        self.language = None
        self.title = ""
        self.in_title = False
        self.text = path.read_text(encoding="utf-8")
        self.feed(self.text)
        # Most page markup is constructed by JavaScript. Inspect literal
        # source references without executing it; do not call this DOM QA.
        self.literal_links = re.findall(r'<a\b[^>]*\bhref=[\"\']([^\"\']+)[\"\']', self.text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.append(attrs["id"])
        if tag == "html":
            self.language = attrs.get("lang")
        if tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])
        if tag == "img":
            self.images.append(attrs)
        if tag == "h1":
            self.headings.append(attrs)
        if tag == "title":
            self.in_title = True

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data


def local_link_issues(documents):
    issues = []
    checked = 0
    for document in documents:
        for href in set(document.links + document.literal_links):
            if "${" in href or "{{" in href:
                continue
            parsed = urlsplit(href)
            if parsed.scheme or parsed.netloc:
                continue
            if not parsed.path:
                # JS-generated target IDs require browser verification.
                continue
            checked += 1
            target = (document.path.parent / unquote(parsed.path)).resolve() if parsed.path else document.path.resolve()
            if not target.is_relative_to(ROOT):
                issues.append(f"{document.path.name}: out-of-project link {href}")
                continue
            if not target.exists():
                issues.append(f"{document.path.name}: missing target {href}")
                continue
            # File existence is checked; dynamic fragment resolution is not.
    return checked, issues


class WebsiteNavigationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.documents = [Document(SITE / page) for page in PAGES]

    def test_literal_local_link_file_targets_exist(self):
        checked, issues = local_link_issues(self.documents)
        self.assertGreater(checked, 10)
        self.assertEqual(issues, [])

    def test_no_duplicate_ids_in_static_html_shells(self):
        for doc in self.documents:
            with self.subTest(page=doc.path.name):
                self.assertEqual([key for key, count in Counter(doc.ids).items() if count > 1], [])

    def test_each_page_has_title_language_and_application_shell(self):
        for doc in self.documents:
            with self.subTest(page=doc.path.name):
                self.assertTrue(doc.title.strip())
                self.assertEqual(doc.language, "en")
                self.assertEqual(doc.ids.count("app"), 1)

    def test_images_declare_alternative_text(self):
        for doc in self.documents:
            for attrs in doc.images:
                with self.subTest(page=doc.path.name, image=attrs.get("src")):
                    self.assertIn("alt", attrs)

    def test_september_audit_fragments_and_sources_are_stable(self):
        page = Document(SITE / "september-audits.html")
        home = self.documents[0]
        self.assertIn('"september-audits.html"', home.text)
        self.assertIn("index.html", page.links)
        for fragment in (
            "bounded-screen", "successor-screen", "attribution-audit", "biology-pilot", "sympy-gate",
            "time-attribution", "overnight-replay", "family-repair", "speedup-census", "c40-memory", "sources",
        ):
            with self.subTest(fragment=fragment):
                self.assertEqual(page.ids.count(fragment), 1)
                self.assertIn("#" + fragment, page.links)
        self.assertEqual(local_link_issues([page])[1], [])
        # Every evidence link is pinned to one commit and names a tracked file.
        prefix = "https://github.com/Relative0/Correspondence_Matrices/blob/"
        pinned = [link for link in page.links if link.startswith(prefix)]
        self.assertGreaterEqual(len(pinned), 25)
        revisions = {link[len(prefix):].split("/", 1)[0] for link in pinned}
        self.assertEqual(len(revisions), 1)
        self.assertRegex(revisions.pop(), r"^[0-9a-f]{40}$")
        for link in pinned:
            with self.subTest(link=link):
                self.assertTrue((ROOT / unquote(link[len(prefix):].split("/", 1)[1])).is_file())

    def test_september_audit_figures_match_their_reports(self):
        text = (SITE / "september-audits.html").read_text(encoding="utf-8")
        audits = ROOT / "docs/audits"
        note = ROOT / "docs/research/c16_c21_exact_decomposition_software_note_2026_09_16"
        quoted = {
            audits / "2026-09-13-cm-benchmark-campaign/results-analysis-001/REPORT.md": ("1.365", "1.728", "53.604", "71.501"),
            audits / "2026-09-13-cm-benchmark-campaign/successor-results-analysis-001/REPORT.md": ("0.531170", "0.427506", "1.883", "0.834794", "2.236917"),
            audits / "2026-09-14-cm-benchmark-attribution/REPORT.md": ("41-entry", "22 closed and 190 open"),
            audits / "2026-09-15-cm-biology-sessions/REPORT.md": ("288 sessions", "189.50", "1.0025", "1.0132", "6,086", "5,253", "0.9867", "1.0247"),
            audits / "2026-09-15-cm-sympy-development-gate/NO_GO.md": ("1.0384", "0.6923", "0.7043", "0.9383", "0.9076", "0.9942", "0.9843", "0.9129", "1.0073", "186"),
            audits / "2026-09-15-cm-time-attribution-deep-dive/TASK_FINDINGS.md": ("70/70", "44.120", "0.439/0.575", "1.153/1.136", "0.757/0.890", "22.107", "68.9%", "28.4%"),
            audits / "2026-09-15-cm-overnight-local-portfolio/REPORT.md": ("271 of 271", "1912 total", "1819 passed", "45 failed", "39 errored", "9 skipped"),
            audits / "2026-09-15-cm-family-repair/OPPORTUNITIES.md": ("9–11%", "8–14 us"),
            audits / "2026-09-16-cm-mathematical-speedups/REPORT.md": ("2,310", "1,821", "61/64", "0/18"),
            audits / "2026-09-16-cm-cut-fusion-phase2/ADJUDICATION.md": ("0.4932x", "1.10x", "all seven paired rounds"),
            note / "C40_CONFIRMATION_MEMORY_AND_CONTRACT_ADAPTER.md": ("33,587,200", "19,165,184", "33,497,088", "18,653,184", "13,631,488", "7,663,616", "10,052,031", "4,671,751", "1.75", "1.80", "1.78", "2.15"),
        }
        for path, figures in quoted.items():
            report = path.read_text(encoding="utf-8")
            for figure in figures:
                with self.subTest(report=path.name, figure=figure):
                    self.assertIn(figure, report)
                    digits = figure.split()[0].rstrip("x%").replace("-entry", "")
                    if "/" in digits:
                        for part in digits.split("/"):
                            self.assertIn(part, text)
                    elif digits.isdigit() and len(digits) == 4:
                        self.assertIn(f"{int(digits):,}", text)
                    else:
                        self.assertIn(digits, text)

    def test_applied_study_fragments_are_stable_in_static_html(self):
        page = Document(SITE / "applied-benchmarks.html")
        home = self.documents[0]
        self.assertIn('"applied-benchmarks.html"', home.text)
        self.assertIn("index.html", page.links)
        for fragment in (
            "evidence-audit", "campus-power", "agreement-and-evidence", "algorithmic-progress",
            "training-compute", "public-text", "sources",
        ):
            with self.subTest(fragment=fragment):
                self.assertEqual(page.ids.count(fragment), 1)
                self.assertIn("#" + fragment, page.links)
        for fragment in (
            "coverage-pilot", "equivalence-pilot", "routing-pilot",
            "compatible-worlds-pilot", "adaptive-querying-pilot",
        ):
            with self.subTest(fragment=fragment):
                self.assertEqual(page.ids.count(fragment), 1)
        self.assertEqual(local_link_issues([page])[1], [])

    def test_shared_navigation_declares_all_entry_pages(self):
        for doc in self.documents:
            with self.subTest(page=doc.path.name):
                for page in PAGES:
                    if page != doc.path.name:
                        self.assertTrue('"' + page + '"' in doc.text, f"missing declared route: {doc.path.name} -> {page}")

    def test_no_template_placeholders_or_absolute_machine_links(self):
        for doc in self.documents:
            with self.subTest(page=doc.path.name):
                for token in ("/*__CM_CSS__*/", "/*__CM_LIB__*/", "/*__CM_DATA__*/"):
                    self.assertNotIn(token, doc.text)
                self.assertFalse(any(href.lower().startswith(("file:", "c:/", "c:\\")) for href in doc.links))


if __name__ == "__main__":
    unittest.main()
