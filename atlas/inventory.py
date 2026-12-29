"""Reconcile a pinned Git tree, reviewed URL scope and Atlas citations.

python3 atlas/inventory.py --refresh-live   # requires Playwright + Chromium
python3 atlas/inventory.py                  # offline, reuse frozen live observations
python3 atlas/inventory.py --check          # offline, fail on ledger drift
"""

import argparse
import concurrent.futures
import json
from hashlib import sha256
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from functools import lru_cache
from io import BytesIO
from zipfile import ZipFile
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUTPUT = HERE / "coverage.json"
EDITION = json.loads((HERE / "edition.json").read_text())
PIN = EDITION["revision"]
SITE = "deliverables_n22_24/master_explainer_2026_08_03/"
BASE = "https://relative0.github.io/Correspondence_Matrices/"

# Only add a public URL family after reviewing its publication rule and purpose.
PAGES = {
    "index.html": "Orientation and routes",
    "results/atlas/index.html": "Previous Atlas edition",
    "results/atlas/maintenance.html": "Atlas maintenance and evidence conventions",
    "layperson.html": "Introductory reading",
    "expert.html": "Technical reading",
    "usecases.html": "Applications",
    "investor.html": "Audience-specific brief",
    "feature-model-evidence.html": "Configuration evidence",
    "learning-neural-evidence.html": "Learning and selector economics",
    "data-downloads.html": "Download directory",
    "latest-results.html": "Dated results",
    "late-scan-status.html": "Closed and pending gates",
    "p-series-study-guide.html": "Study guide",
    "findings.html": "Findings directory",
    "applied-benchmarks.html": "Applied evidence",
    "results/2026-10-13/benchmarks/index.html": "Benchmark evidence",
    "results/2026-10-14/cpu-pilots/index.html": "CPU pilot trials",
    "results/2026-10-14/packed-crossover/index.html": "Crossover trials",
    "results/2026-12-29/cm-performance/index.html": "Performance studies",
}
NEURAL_ROUTES = ("neural/index.html", "neural/learning-neural-evidence.html")
ROOT_DATA = {
    "2026-09-11": "affine-final-indexed affine-indexed-paired bucket-final-array-analysis bucket-final-fixtures bucket-final-verification cache-confirmation file-and-independent-count file-memory-corrected native-batch-final-gate packed-mask-confirmation",
    "2026-09-12": "application-research-summary component-historical-closure count-closures-summary frontier-research-summary",
    "2026-09-13": "fair-feature-model-lifecycle",
}
DATA_GROUPS = (
    "2026-09-16/cm-post-integration-confirmation/",
    "2026-10-13/benchmarks/",
    "2026-10-14/cpu-pilots/",
    "2026-10-14/packed-crossover/",
    "2026-12-29/cm-performance/",
    "atlas/",
)
DECOMPOSITION = "results/2026-09-16/exact-count-and-decomposition/"
DECOMPOSITION_FILES = (
    "REPORT.md", "PUBLIC-SUMMARY.json", "PUBLICATION-MANIFEST.json",
    "cudd-benchmark.json", "cudd-memory-summary.json", "cut-fusion-verification.json",
)
DATA_EXACT = {
    f"results/{date}/{name}.json" for date, names in ROOT_DATA.items() for name in names.split()
} | {DECOMPOSITION + name for name in DECOMPOSITION_FILES}

# These fragments identify reviewed sections. Dynamic controls and heterogeneous
# navigation sections are counted, but never become inferred knowledge edges.
FRAGMENTS = {
    "index.html": ["latest-evidence"],
    "applied-benchmarks.html": ["campus-power", "agreement-and-evidence", "reproductions", "sources"],
    "feature-model-evidence.html": ["correctness", "comparisons", "gaps", "scope", "downloads"],
    "learning-neural-evidence.html": ["economics", "exact-controls"],
    "latest-results.html": ["bucket-count", "bucket-memory", "post-integration-confirmation", "evidence-frontiers", "exact-count-and-decomposition"],
    "results/2026-12-29/cm-performance/index.html": [f"study-{i}" for i in range(5)],
}
DOC_SET = {
    "README.md", "INSTALL.md", "REFACTOR_NOTES.md", "ROBDD_CM_equivalence_report.md",
    "ROBDD_CM_fair_comparison_report.md", "CM_experiment_A_related_families_report.md",
    "CM_experiment_B_partial_contexts_report.md", "CM_experiment_C_operator_difference_quotient_report.md",
    "CM_ir_cost_report.md", "CM_bitset_boundary_report.md", "CM_no_reinflation_report.md",
    "CM_parallel_validation_report.md", "CM_parallel_stress_test_report.md",
    "CM_final_robustness_report.md", "CM_partial_hybrid_report.md", "CM_pre_writing_validation_report.md",
    "CM_speedup_investigation_phase1.md", "CM_speedup_phase2_report.md", "CM_tierC_rescope_report.md",
    "CUDD_ROBDD_extraction_report.md", "docs/CM-Comparisons-Draft.pdf", "docs/cmbench_architecture.md",
    "docs/CM_COMPUTATION_DEEP_TECHNICAL_DOSSIER.md", "docs/research/CM_COMPUTATION_DEEP_TECHNICAL_DOSSIER.md",
    "paper_program/README.md", "paper_program/PAPER_WORKBENCH_STATUS.md",
    "paper_program/05_manuscript/DRAFT_STATUS.md", "paper_program/05_manuscript/main.tex",
    "paper_program/05_manuscript/appendix_proofs.tex", "paper_program/05_manuscript/main.pdf",
    "paper_program/05_manuscript/check_manuscript.py", "docs/video_factory/VIDEO_CATALOG.md",
    "docs/video_factory/cm_tutorial_curriculum_v1.py", "docs/video_factory/cm_tutorial_curriculum_v2.py",
    "docs/video_factory/cm_tutorial_series_v1.py", "docs/video_factory/cm_tutorial_series_v2.py",
    "bench_sweep.html", "bench_robdd_cm_balanced_all_vars_raw.csv",
    "deliverables_n22_24/cm_benchmark_charts.html", "deliverables_n22_24/cm_head_to_head_explained.html",
    "deliverables_n22_24/displays_2026_08_03/cm_benchmark_refresh_charts_2026_08_03.html",
    "paper_program/00_sources/CorrespondenceMatrices-original-2018.pdf",
    "paper_program/00_sources/CorrespondenceMatrices-original-1_0_1.tex",
    "paper_program/00_sources/Correspondence-Matrices-A-Novel-Form-of-Computation.pdf",
    "paper_program/00_sources/Correspondence-Matrices-A-Novel-Form-of-Computation.tex",
    "docs/research/downloads/README.md",
    "cm_ir.py", "cm_build.py", "cm_build_lazy.py", "cm_build_pair.py",
    "cm_lm.py", "cm_exprlib.py", "cm_token.py", "cm_pair.py", "cm_operator_difference.py",
    "cm_parallel.py", "cm_render.py", "bitset_backend.py", "numba_backend.py", "cm_bench.py",
    "cmbench/cli.py", "run_paper_benchmarks.ps1", ".github/workflows/publish-results-site.yml",
    "cm_transform_2x2_table.csv", "operator_quotient_2x2_table.csv",
}
DOC_PATTERNS = (
    r"docs/audits/2026-09-13-cm-fair-feature-model/(REPORT\.md|PREPARATION\.json|VERIFICATION-v3\.json|FINAL-MANIFEST\.json|attempt-004/evidence\.zip|source-v3/(?:PROTOCOL\.json|historical-cases\.jsonl|scripts/cm_fair_feature_model_(?:benchmark|prepare|verify)\.py))",
    r"docs/audits/2026-09-(?:11-cm-(?:performance|scalar-research|bucket-counts)|12-cm-(?:application-evidence|count-closures|evidence-frontiers|final-public-evidence))/(?:REPORT\.md|FINAL-MANIFEST\.json|PUBLIC-RESULTS\.json|VERIFICATION\.json|verification\.json|PROTOCOL\.json|FIXTURES\.json|ADMISSION\.json)",
    r"docs/audits/2026-09-16-cm-cut-fusion-phase2/(?:ADJUDICATION\.md|phase2-verification\.json|stage-[ab]-(?:development-results|locked_confirmation-results|results(?:-v[234])?)\.json)",
    r"docs/audits/2026-08-25-cm-deep-performance/(?:memo_ablation_epfl_[0-9_]+_(?:raw\.csv|summary\.json)|memo_ablation_epfl_combined_summary\.json|(?:profiled_smoke|post_memo_smoke)_(?:phases\.csv|raw\.csv|summary\.json))",
    r"docs/recognition/LEARNING_MILESTONE_C\d+_[A-Z0-9_]+\.md",
    r"deliverables_n22_24/b1_e3_replay_2026_08_03/[^/]+\.(?:md|json|csv)",
    r"scripts/cm_fair_feature_model_(?:benchmark|prepare|verify)\.py",
    r"paper_program/01_audit/(?:EVALUATION_PROTOCOL_V[1-3]|CLAIM_PROOF_LEDGER|EXPERIMENT_EVIDENCE_AUDIT|FORMAL_PROOF_PACKAGE|IMPLEMENTATION_SEMANTICS_MAP|PAIR_COMPILER_CONTRACT|TYPED_SEMANTIC_SPECIFICATION)\.md",
    r"docs/CM_NOTATION_STANDARD_V[1-4]\.md",
    r"docs/research/readers/(SIMPLE-ONE-PAGER|MASTER-EXPLAINER|TECHNICAL-SUMMARY|CM-USE-CASES)\.md",
    r"docs/video_factory/deep_series/examples/ex-(circuit-cone|feature-model|policy-revisions|recognition-graph|repeated-subexpression|truth-layout-4)\.json",
    r"docs/research/CM_(ARCHITECTURE_(AWARE_COMPARISON_REFRESH|AUDIT_DISPOSITION|COMPARISON_FREEZE|QUERY_LADDER)|BUCKET_COUNT_|PACKED_QUERY_|PACKED_STREAM_|PROJECTED_COUNT_API|SCALAR_QUERY_APIS|H6_FRESH_PROCESS_MEMORY_AND_ESTIMATOR_RESULT|HARDWARE_BEHAVIOR_CHANGE_CORPUS_RESULT|HARDWARE_REVISION_FEASIBILITY_RESULT|INCREMENTAL_REVISION_LOCAL_GATE_RESULT|LEARNING_DECISION_SURFACE|RESTRICTED_EVALUATOR_IMPLEMENTATION).*\.md",
    r"(paper_(exact|large_n|robustness|sampled|stress)|codex_phase[2-5]_(equiv|family|nr|partial|smoke)|smoke_(family_related|partial_contexts|robdd)).*\.csv",
    r"cmbench/backends/(bitset_engine|bitset_utils|robdd_dd|packed_queries|packed_stream_io|packed_mask_cache|native_count|native_restriction|projected_counts?|bucket_counts|bucket_numpy)\.py",
    r"cmbench/expr/(eval|families|generators|visitors|equivalence|partial_contexts)\.py",
    r"cmbench/reporting/(csv_io|summary_tables|provenance)\.py",
    r"prototypes/cudd_apa/(README\.md|validate\.py|benchmark\.py|results/(benchmark|memory-summary)\.json)",
)
SOURCE_FILE = re.compile("|".join(f"(?:{s})" for s in DOC_PATTERNS))
# Classification is at path level. Unknown substantive files stay unreviewed.
# Blocked fields and topics receive aggregate counts only, even when their
# filenames match a generally eligible directory or pattern.
EXCLUDED = re.compile(
    r"crypt|factoris(?:e|ation)|factoriz|factoring|semiprime|cipher|discrete.log|"
    r"key.recover|cryptanaly|(?:^|[/_.-])(?:rsa|aes|ecd[lhs]|sbox|lattice|attack|security|credential|secrets?|private)(?:[/_.-]|$)|"
    r"(?:^|/)\.env(?:\.|$)|/upstream/|/vendor/|/node_modules/|/docker/|(?:^|/)(?:AGENTS|AGENT_HANDOFF)[^/]*\.md$|"
    r"(?:PROMPT|KICKOFF)[^/]*\.md$|/video_factory/(?:runpod|proofs|renderer_briefs|schemas|fixtures|tests)/|"
    r"\.(?:png|ico|svg|jpg|webp|mp[34]|ttf|woff2?|aux|blg|dvi|out|log|pyc)$",
    re.I,
)
DOMAINS = (
    (SITE, "Site source, generated pages and downloads"),
    ("deliverables_n22_24/", "Earlier reports and reproduction bundles"),
    ("docs/audits/", "Historical experimental and audit artefacts"),
    ("docs/recognition/", "Recognition run records"),
    ("docs/research/", "Research and reader documentation"),
    ("docs/video_factory/", "Education and production assets"),
    ("docs/", "Project documentation"),
    ("cmbench/", "Python package"),
    ("scripts/", "Tooling and experiment drivers"),
    ("tests/", "Test suite"),
    ("native/", "Native implementations"),
    ("prototypes/", "Prototype implementations"),
    ("paper_program/", "Paper, review and manuscript workbench"),
)


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def tree():
    result = {}
    for item in git("ls-tree", "-r", "-z", PIN).split(b"\x00"):
        if item:
            header, name = item.split(b"\t", 1)
            if header.split()[1] == b"blob":
                result[name.decode()] = header.split()[2].decode()
    return result


def take_citations():
    references = defaultdict(set)
    live = defaultdict(set)

    def record(sources, owner):
        for source in sources:
            references[source["path"]].add(owner)
            if source.get("live"):
                target = urlsplit(source["live"])
                if target.scheme or target.netloc or target.path.startswith("/") or ".." in target.path.split("/"):
                    raise ValueError(f"Expected a relative live citation for {owner}")
                live[target.path].add(unquote(target.fragment))

    for path in [HERE / name for name in EDITION["registries"]]:
        registry = json.loads(path.read_text())
        if not isinstance(registry, dict):
            continue
        for node in registry.get("nodes", []):
            for claim in node.get("claims", []):
                record(claim.get("sources", []), node["id"])
        for edge in registry.get("edges", []):
            owner = edge.get("id") or f'{edge["from"]} —{edge["type"]}→ {edge["to"]}'
            record(edge.get("sources", []), owner)
    return references, live


@lru_cache(None)
def pass_paths():
    return json.loads((HERE / "reviewed-sources.json").read_bytes())


@lru_cache(None)
def reviewed_paths():
    return set(pass_paths()["reviewed_paths"])


# Match only source snapshots of the reviewed forward-evaluation campaigns.
# Repeated copies inside a source package do not supply independent timings.
SNAPSHOT_FAMILY = re.compile(
    r"docs/audits/2026-08-25-cm-deep-performance/"
    r"(?:reruns/campaign-20260826-132038/)?"
    r"(?:memo|baseline|post_memo|profiled|symmetric_v3|selector_replay)"
    r"[a-z0-9_]*_source_snapshot/(.+)"
    r"|docs/research/verification/(?:session-contract-v1|session-known-change-v1|"
    r"measurement-contract-v[23]|native-contract-v1(?:-final)?)-2026-08-28/source_snapshot/(.+)"
    r"|deliverables_n22_24/corrections_2026_08_25/(?:[^/]+/)*[a-zA-Z0-9_-]+_source_snapshot/(.+)"
)
SNAPSHOT_FILES = {
    "bitset_backend.py", "cm_ir.py", "cm_bench.py", "cm_exprlib.py",
    "cmbench/cli.py", "cmbench/backends/bitset_engine.py", "cmbench/output_budget.py",
    "cmbench/reporting/provenance.py", "cmbench/reporting/summary_tables.py",
}


def snapshot_target(path):
    match = SNAPSHOT_FAMILY.fullmatch(path)
    if match:
        target = next(name for name in match.groups() if name)
        if target in SNAPSHOT_FILES:
            return target
    return None


def route_map(files, citations):
    routes = {route: SITE + route for route in PAGES}
    for path in files:
        if not path.startswith(SITE + "results/"):
            continue
        route = path[len(SITE):]
        if EXCLUDED.search(path):
            continue
        if route in DATA_EXACT or path in reviewed_paths() or route.startswith(tuple("results/" + group for group in DATA_GROUPS)):
            routes[route] = path
        # Some public source downloads are immutable copies of the corresponding
        # implementation. Only include originals within the reviewed path scope.
        prefix = DECOMPOSITION + "sources/"
        if route.startswith(prefix):
            source = route[len(prefix):]
            if source in files and (source in DOC_SET or SOURCE_FILE.fullmatch(source)):
                routes[route] = path
    for route in citations:
        if SITE + route in files:
            routes[route] = SITE + route
        else:
            raise ValueError(f"Cited live path lacks a pinned source: {route}")
    return routes


def normalize(href):
    url = urlsplit(href)
    base = urlsplit(BASE)
    if url.netloc == base.netloc and url.path.startswith(base.path):
        path = unquote(url.path[len(base.path):])
        return path + "index.html" if not path or path.endswith("/") else path
    return None


def fetch(route, method):
    request = urllib.request.Request(BASE + quote(route, safe="/"), method=method)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read() if method == "GET" else b""
    except urllib.error.HTTPError as error:
        return error.code, b""
    except (OSError, TimeoutError):
        return None, b""


def file_request(route):
    # Read HTML only. HEAD requests are enough to distinguish hosted downloads
    # from repository-only sources without loading or opening research archives.
    method = "GET" if route.endswith(".html") or route == "neural/publication-manifest.json" else "HEAD"
    status, body = fetch(route, method)
    return route, (status, body)


def render_page(browser, route, body):
    # TLS is verified by urllib above. Replay that anonymous response at its
    # actual URL in a new context and deny subrequests, including external ones.
    page = browser.new_page()
    url = BASE + route

    def supply(request):
        if request.request.url == url and request.request.is_navigation_request():
            request.fulfill(body=body, content_type="text/html; charset=utf-8")
        else:
            request.abort()

    try:
        page.route("**/*", supply)
        page.goto(url, wait_until="load")
        anchors = page.locator("a[href]").evaluate_all("links => links.map(a => a.href)")
        ids = set(page.locator("[id]").evaluate_all("items => items.map(e => e.id)"))
        return anchors, ids
    finally:
        page.close()


def download_paths(routes, aliases, files):
    public_paths = {**routes, **{route: path for path, route in aliases.items()}}
    return {route: path for route, path in public_paths.items()
            if path in reviewed_paths() and Path(path).suffix.lower() in {".md", ".pdf", ".json", ".csv", ".py"}
            and int(git("cat-file", "-s", files[path])) <= 2_000_000}


def crawl(routes, files, citations):
    from playwright.sync_api import sync_playwright

    all_routes = sorted(set(routes) | set(NEURAL_ROUTES) | {"neural/publication-manifest.json"})
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        fetched = dict(pool.map(file_request, all_routes))
    status, payload = fetched["neural/publication-manifest.json"]
    copies = {}
    manifest_count = None
    if status == 200:
        names = json.loads(payload)["files"]
        manifest_count = len(names)
        copies = {name.removeprefix("evidence/"): "neural/" + name for name in names if name.startswith("evidence/")}
    named_copies = {
        p: r for p, r in copies.items() if p in files and not EXCLUDED.search(p)
        and (p in DOC_SET or p in reviewed_paths() or SOURCE_FILE.fullmatch(p))
    }
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        fetched.update(pool.map(file_request, named_copies.values()))
    for path, route in named_copies.items():
        record = names[route.removeprefix("neural/")]
        source_bytes = git("cat-file", "blob", files[path])
        if len(source_bytes) != record["bytes"] or sha256(source_bytes).hexdigest() != record["sha256"]:
            raise ValueError("Neural manifest differs from its pinned publication source: " + path)
    all_routes = sorted(fetched)
    # Compare the actual served bytes for new, individually selected small
    # documents, including the standalone paper and the neural file mirrors.
    verify = download_paths(routes, named_copies, files)

    def check_download(route):
        path = verify[route]
        status, content = fetch(route, "GET")
        return route, {"http": status, "matches_pinned_bytes": status == 200 and content == git("cat-file", "blob", files[path])}
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        checked_downloads = dict(pool.map(check_download, sorted(verify)))

    inbound = defaultdict(set)
    repository_targets = set()
    pages = {}
    with sync_playwright() as playwright:
        executable = os.environ.get("CHROMIUM_PATH") or shutil.which("chromium") or shutil.which("google-chrome")
        browser = playwright.chromium.launch(executable_path=executable)
        try:
            for route in sorted(set(PAGES) | set(NEURAL_ROUTES)):
                status, body = fetched[route]
                observation = {"http": status}
                if status == 200:
                    urls, ids = render_page(browser, route, body)
                    for href in urls:
                        target = normalize(href)
                        if target in fetched and target != route:
                            inbound[target].add(route)
                        parsed = urlsplit(href)
                        gh = re.fullmatch(r"/Relative0/Correspondence_Matrices/(?:blob|raw)/(?:main|[a-f0-9]{40})/(.+)", parsed.path, re.I)
                        if parsed.hostname == "github.com" and gh:
                            repo_path = unquote(gh[1])
                            if repo_path in files:
                                repository_targets.add(repo_path)
                    desired = set(FRAGMENTS.get(route, [])) | (citations.get(route, set()) - {""})
                    observation.update({
                        "anchor_elements": len(urls),
                        "element_ids": len(ids),
                        "verified_sections": sorted(desired & ids),
                    })
                    if route in routes:
                        matches = body == git("cat-file", "blob", files[routes[route]])
                        observation["matches_pinned_bytes"] = matches
                    elif route == NEURAL_ROUTES[1]:
                        observation["matches_neural_index_bytes"] = body == fetched[NEURAL_ROUTES[0]][1]
                pages[route] = observation
        finally:
            browser.close()

    # Record only metadata for the positive scope; never serialize unseen hrefs.
    repo_links = sorted(p for p in repository_targets if not EXCLUDED.search(p) and (p in DOC_SET or p in reviewed_paths() or SOURCE_FILE.fullmatch(p)))
    homepage_status, homepage_body = fetch("", "GET")
    reachable = {"index.html"}
    while True:
        new = {target for target, parents in inbound.items() if reachable & parents}
        if new <= reachable:
            break
        reachable |= new
    return {
        "homepage": {
            "url": BASE, "http": homepage_status,
            "matches_index_html": homepage_status == 200 and homepage_body == fetched["index.html"][1],
        },
        "pages": pages,
        "download_byte_checks": checked_downloads,
        "status": {r: fetched[r][0] for r in all_routes if r not in pages},
        "discovery": {
            r: ("homepage" if r == "index.html" else "reachable from homepage" if r in reachable
                else "linked by another inventoried page" if inbound.get(r) else "tree or manifest only")
            for r in all_routes
        },
        "neural_manifest_evidence": {
            "manifest_files": manifest_count,
            "file_aliases": len(copies),
            "original_paths_present_at_pin": sum(p in files for p in copies),
            "enumerated_aliases": named_copies,
            "verified_source_digests": len(named_copies),
            "path_rule": "neural/evidence/<original repository path>",
            "verification": "All aliases were checked for manifest membership and matching original path. For the enumerated subset, the original blob was checked against the exported manifest size and SHA-256; its public route received an HTTP HEAD check.",
        },
        "selected_repo_links_seen": repo_links,
    }


def domain(path):
    return next((label for prefix, label in DOMAINS if path.startswith(prefix)), "Root and project support")


def group_copies(canonical):
    groups = defaultdict(list)
    for copy, original in canonical.items():
        groups[original].append(copy)
    return groups


def inventory(files, routes, live, cited, citations):
    absent = cited.keys() - files.keys()
    if absent:
        raise ValueError(f"{len(absent)} cited repository paths absent from evidence revision")
    by_path = {p: url for url, p in routes.items()}
    by_path.update(live["neural_manifest_evidence"]["enumerated_aliases"])
    reviewed = reviewed_paths()
    # Five manuscript illustrations and their raster previews have a reviewed
    # edition history. Include only those individually named art files.
    figure_asset = re.compile(r"paper_program/04_figures/figure_(?:01_boolean_operator_contraction|02_numeric_representation_map|02_representation_map|03_operand_alignment_and_fusion|04_lm_valuation_and_pairing)(?:\.svg|_preview\.png)\Z")
    if reviewed - files.keys() or any(EXCLUDED.search(p) and not figure_asset.fullmatch(p) for p in reviewed):
        raise ValueError("Second-pass path is absent from its pin or outside the reviewed scope")
    selected = {p for p in files if not EXCLUDED.search(p) and (p in DOC_SET or SOURCE_FILE.fullmatch(p))} | set(cited) | set(by_path)
    snapshots = {p: target for p in files if not EXCLUDED.search(p) and (target := snapshot_target(p))}
    selected.update(reviewed | snapshots.keys() | set(snapshots.values()))
    # Group Atlas assets copied verbatim by the original generator as well.
    selected.update(p for p in ("atlas/coverage.json", "atlas/maintenance.html",
                    "docs/atlas/atlas-ui.js", "docs/atlas/atlas-ui.css") if p in files)
    # Preserve the original experiment path alongside exact public-download copies.
    downloaded = {files[p] for p in by_path if p.startswith(SITE + "results/") and not p.endswith(".html")}
    originals = {p for p, blob in files.items() if blob in downloaded and p.startswith("docs/audits/") and not EXCLUDED.search(p)}
    selected.update(originals)
    for family in pass_paths()["related_sources"]:
        paths = family["paths"]
        if len(set(paths)) < 2 or set(paths) - selected:
            raise ValueError("Related source family lacks two distinct inventoried paths: " + family["title"])
    archive_matches = pass_paths()["archive_matches"]
    for match in archive_matches:
        if {match["archive"], match["matches"]} - selected:
            raise ValueError("Archive copy is missing an inventoried source")
        with ZipFile(BytesIO(git("cat-file", "blob", files[match["archive"]]))) as archive:
            member = archive.read(match["member"])
        if member != git("cat-file", "blob", files[match["matches"]]):
            raise ValueError("Archived member differs from its declared standalone copy")
    # Detect literal copies by Git blob identity. Choose the expressly cited
    # source, then the repository's non-publication copy and shortest path.
    equivalent = defaultdict(list)
    for path in sorted(selected):
        equivalent[files[path]].append(path)
    canonical = {}
    for paths in equivalent.values():
        winner = min(paths, key=lambda p: (p in snapshots, p not in cited, p in by_path, len(p), p))
        for path in paths:
            if path != winner:
                canonical[path] = winner

    results = []
    counts = defaultdict(Counter)
    for path in sorted(files):
        group = domain(path)
        if path not in selected:
            counts[group]["out-of-scope" if EXCLUDED.search(path) else "not-reviewed"] += 1
            continue
        route = by_path.get(path)
        disposition = "duplicate" if path in canonical else "included"
        detail = {"path": path, "domain": group}
        if route:
            detail["route"] = route
            status = live["pages"].get(route, {}).get("http", live["status"].get(route))
            if status != 200:
                disposition = "inaccessible"
        elif path in live["selected_repo_links_seen"]:
            detail["discovery"] = "repository target in rendered page"
        else:
            detail["discovery"] = "repository inventory"
        if path in snapshots:
            target = snapshots[path]
            detail["snapshot_of_path"] = target
            detail["matches_maintained_bytes"] = files[path] == files[target]
        if path in reviewed:
            detail["pass_2_observation"] = pass_paths()["reviewed_paths"][path]
        if path in canonical:
            detail["same_bytes_as"] = canonical[path]
        if path in cited:
            detail["registry_references"] = sorted(cited[path])
        detail["disposition"] = disposition
        counts[group][disposition] += 1
        results.append(detail)

    public_root_pages = sum("/" not in name for name in PAGES)
    result_files = sum(p.startswith(SITE + "results/") for p in files)
    neural_files = live["neural_manifest_evidence"]["manifest_files"]
    site_file_count = public_root_pages + result_files + 3 + neural_files + 1 if neural_files is not None else None
    # The edition we reviewed is itself in the evidence tree. The comparison
    # remains reproducible in CI with only that single commit fetched.
    previous = json.loads(git("show", PIN + ":atlas/coverage.json"))
    old_paths = {row["path"] for row in previous["paths"]}
    old_routes = set(previous["live"]["discovery"])
    return {
        "version": 2,
        "change_from_previous": {
            "previous_evidence_pin": previous["revision"],
            "previous_edition_at": PIN,
            "newly_named_paths": len(selected - old_paths),
            "previously_named_paths_retained": len(selected & old_paths),
            "newly_checked_routes": sorted(live["discovery"].keys() - old_routes),
            "previously_checked_routes_retained": len(live["discovery"].keys() & old_routes),
            "method": "Compared with the previous public ledger, by repository path and Pages route. New paths may include material first created by the previous release."
        },
        "edition": EDITION["edition"],
        "duplicate_groups": [
            {"canonical": winner, "copies": sorted(others), "git_blob": files[winner]}
            for winner, others in sorted(group_copies(canonical).items())
        ],
        "related_sources": pass_paths()["related_sources"],
        "archive_matches": archive_matches,
        "revision": PIN,
        "base_url": BASE,
        "scope": [
            "Repository census counts every pinned blob once. Included means enumerated within this Atlas scope. Only registry_references identify cited claim or relationship evidence.",
            "Live snapshot uses anonymous HTTPS. The main pages, previous Atlas pages and selected dated result pages are compared byte-for-byte with the evidence pin. The two neural pages use rewritten evidence routes. Chromium inventories rendered HTML, with subrequests disabled. Downloads receive HEAD checks; cited papers and experimental records have separate source checks.",
            "Discovery traverses the selected rendered page links starting at index.html. Tree or manifest only means no inbound link from a selected page was seen. Repository links are sampled from those pages, so absence does not establish a file has never been linked.",
            "Equal Git blobs identify literal duplicates. Templates, dated runs, operating systems, controls and phases remain distinct unless their bytes match. Archive membership or file names alone establish no scientific claim.",
            "Not-reviewed counts pinned files that have no individual entry in this edition and do not match a scope exclusion. Out-of-scope counts recognized excluded topics, operational directions, vendored files and presentation/build assets. Neither category is evidence of a scientific result. Their filenames and URLs are withheld. Other branches and unpublished work are outside the pinned-tree denominator.",
        ],
        "workflow": ".github/workflows/publish-results-site.yml",
        "source_layout": {
            "main_html": SITE + "<route>",
            "main_templates": SITE + "cm_*_template.html plus cm_master_shared.js, CSS and evidence data",
            "main_generator": SITE + "cm_master_build_2026_08_03.py",
            "differences": "The main pages share data and presentation code, but have distinct narratives, controls and anchors. Each has a separate entry.",
            "neural_generator": "scripts/cm_neural_site_export.py",
            "neural_duplicates": {"neural/learning-neural-evidence.html": "neural/index.html"},
            "neural_variant": "The standalone export rewrites navigation and evidence paths. Compare its content separately from learning-neural-evidence.html.",
            "notation_versions": "V1–V4 are separately inventoried. The registry identifies the notation convention it uses.",
            "dated_tables": "Root paper_*, codex_phase* and smoke_* tables preserve their corpus and phase labels. Raw rows and summary tables are inventoried separately.",
            "manuscript": "The TeX source and rendered PDF are two forms of a manuscript. The draft-status file records its review limits.",
        },
        "totals": {
            "tree_blobs": len(files),
            "selected_paths": len(results),
            "cited_paths": len(cited),
            "enumerated_uncited_paths": len(selected - cited.keys()),
            "tree_dispositions": {k: sum(c[k] for c in counts.values()) for k in ("included", "duplicate", "inaccessible", "not-reviewed", "out-of-scope")},
            "tree_domains": {k: dict(sorted(v.items())) for k, v in sorted(counts.items())},
            "live_urls": len(live["discovery"]),
            "published_file_denominator": {
                "pinned_copy_rule_root_html_files": public_root_pages,
                "pinned_copy_rule_results_files": result_files,
                "other_root_files": ["og.png", ".nojekyll", "website-release-manifest.json"],
                "neural_manifest_entries": neural_files,
                "neural_manifest_itself": 1,
                "inferred_file_routes_at_evidence_pin": site_file_count,
                "note": "File-route count derives from the pinned workflow and the live neural manifest. The directory homepage aliases an index.html file. Only the separately enumerated live URLs received HTTP checks.",
            },
            "exact_copy_groups": len(set(canonical.values())),
            "reviewed_snapshot_paths": len(snapshots),
            "distinct_cited_live_targets": sum(len(items) for items in citations.values()),
        },
        "live": live,
        "paths": results,
    }


def main():
    args = argparse.ArgumentParser(description=__doc__)
    choice = args.add_mutually_exclusive_group()
    choice.add_argument("--refresh-live", action="store_true")
    choice.add_argument("--check", action="store_true")
    options = args.parse_args()
    files = tree()
    cited, citations = take_citations()
    routes = route_map(files, citations)
    if options.refresh_live:
        live = crawl(routes, files, citations)
    else:
        live = json.loads(OUTPUT.read_text())["live"]
    expected = set(routes) | set(NEURAL_ROUTES) | {"neural/publication-manifest.json"}
    expected.update(live["neural_manifest_evidence"]["enumerated_aliases"].values())
    if expected != set(live["discovery"]):
        sys.exit("URL scope changed; run python3 atlas/inventory.py --refresh-live")
    byte_checked = live["download_byte_checks"]
    expected_checks = download_paths(routes, live["neural_manifest_evidence"]["enumerated_aliases"], files)
    if byte_checked.keys() != expected_checks.keys():
        sys.exit("Download verification scope changed; refresh the live inventory")
    if not all(row["http"] == 200 and row["matches_pinned_bytes"] for row in byte_checked.values()):
        sys.exit("Published reviewed document differs from the evidence pin; reconcile the live source")
    for route, fragments in citations.items():
        observation = live["pages"].get(route, {})
        status = observation.get("http", live["status"].get(route))
        missing = fragments - {""} - set(observation.get("verified_sections", []))
        if status != 200 or missing:
            sys.exit(f"Cited target was not verified at {route} (HTTP {status}, missing {sorted(missing)}); check source and refresh live inventory")
    ledger = inventory(files, routes, live, cited, citations)
    generated = json.dumps(ledger, ensure_ascii=False, indent=2) + "\n"
    if options.check:
        if generated != OUTPUT.read_text():
            sys.exit("Atlas coverage drift; run python3 atlas/inventory.py")
    else:
        OUTPUT.write_text(generated)
    totals = ledger["totals"]
    print(f'{totals["tree_blobs"]} pinned blobs; {totals["selected_paths"]} selected; '
          f'{totals["cited_paths"]} cited; {totals["live_urls"]} live URL observations')


if __name__ == "__main__":
    main()
