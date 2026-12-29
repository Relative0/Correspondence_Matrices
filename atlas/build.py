"""Validate the curated registry and build the static Pages payload, offline."""
import argparse
from functools import lru_cache
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
from urllib.parse import quote, urlsplit
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SITE = ROOT / 'deliverables_n22_24/master_explainer_2026_08_03'
OUTPUT = SITE / 'results/atlas'
ASSETS = ROOT / 'docs/atlas'
REPO = 'https://github.com/Relative0/Correspondence_Matrices'
EDITION = json.loads((HERE / 'edition.json').read_bytes())
PIN = EDITION['revision']


def require(condition, message):
    if not condition:
        raise ValueError(message)


def names(values):
    return isinstance(values, list) and all(isinstance(v, str) and v.strip() for v in values)


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args])


def relative_path(path):
    require(isinstance(path, str) and path and not PurePosixPath(path).is_absolute()
            and not set(path.split('/')) & {'', '.', '..'}
            and not re.search(r'[\\:#?\x00-\x1f]', path), f'Invalid relative path {path!r}')
    return path


@lru_cache(None)
def pinned_bytes(path):
    return git('show', f'{PIN}:{relative_path(path)}')


@lru_cache(None)
def check_live(route):
    parsed = urlsplit(route)
    require(not (parsed.netloc or parsed.scheme or parsed.query), 'Expected a local Pages route')
    path = SITE / relative_path(parsed.path)
    require(path.is_file(), f'Missing live target {route}')
    if parsed.fragment:
        text = path.read_text('utf-8')
        anchor = re.escape(parsed.fragment)
        found = re.search(rf'(?:id=["\']{anchor}["\']|section\(\s*["\']{anchor}["\']|id:\s*["\']{anchor}["\'])', text)
        require(found, f'Missing live anchor: {route}')


@lru_cache(None)
def pdf_length(path):
    # Page counts were checked with pdfinfo; bind them to the exact reviewed bytes.
    record = json.loads((HERE/'pdf-sources.json').read_bytes())[path]
    data = pinned_bytes(path)
    require(data.startswith(b'%PDF-') and sha256(data).hexdigest() == record['sha256'],
            f'PDF differs from its page-count record: {path}')
    return record['pages']


def validate_citations(citations):
    require(isinstance(citations, list) and citations, 'Every claim and edge needs a source')
    for source in citations:
        path = source['path']
        require(set(source) <= {'path', 'lines', 'pages', 'member', 'live', 'label'}, f'Unknown citation field: {path}')
        require(isinstance(source['label'], str) and source['label'].strip(), 'Missing source label')
        data = pinned_bytes(path)
        require(len(source.keys() & {'lines', 'member', 'pages'}) == 1, 'Supply one exact locator per source')
        if 'member' in source:
            with ZipFile(BytesIO(data)) as archive:
                archive.getinfo(relative_path(source['member']))
        elif 'pages' in source:
            pages = source['pages']
            require(isinstance(pages, list) and len(pages) == 2 and all(type(p) is int for p in pages)
                    and 1 <= pages[0] <= pages[1] <= pdf_length(path), f'Invalid PDF page range: {path}')
        else:
            rows = source['lines']
            require(isinstance(rows, list) and len(rows) == 2 and all(type(i) is int for i in rows)
                    and 1 <= rows[0] <= rows[1] <= len(data.decode('utf-8-sig').splitlines()), f'Invalid line range: {source}')
        if 'live' in source:
            check_live(source['live'])


def registry():
    require(EDITION['schema'] == 1 and re.fullmatch('[0-9a-f]{40}', PIN), 'Invalid edition or pin')
    require(git('rev-parse', '--verify', PIN + '^{commit}').decode().strip() == PIN, 'Source pin is not a commit')
    nodes, edges = [], []
    for name in EDITION['registries']:
        data = json.loads((HERE / relative_path(name)).read_bytes())
        require(set(data) == {'nodes', 'edges'}, f'Invalid registry {name}')
        nodes.extend(data['nodes'])
        edges.extend(data['edges'])
    ids, labels = set(), {}
    for node in nodes:
        key = node['id']
        require(set(node) == {'id','title','type','group','aliases','terms','claims'}, f'Invalid node fields: {key}')
        require(re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', key) and key not in ids, f'Duplicate or malformed ID: {key}')
        ids.add(key)
        require(node['type'] in EDITION['types'] and node['group'] in EDITION['chapters'], f'Invalid classification: {key}')
        require(names(node['aliases']) and names(node['terms']) and node['claims'], f'Invalid search terms or claims: {key}')
        aliases = [a.casefold().strip() for a in node['aliases']]
        require(len(aliases) == len(set(aliases)), f'Duplicate alias in {key}')
        for title in [key, node['title'], *node['aliases']]:
            normalized = ' '.join(title.casefold().replace('-', ' ').split())
            require(normalized and labels.setdefault(normalized, key) == key, f'Ambiguous title/alias: {title}')
        for claim in node['claims']:
            require(set(claim) in ({'text', 'sources'}, {'text', 'sources', 'format'}) and claim.get('format', 'prose') in ('prose', 'command') and isinstance(claim['text'], str) and claim['text'].strip(), f'Empty or invalid claim: {key}')
            validate_citations(claim['sources'])
    triples = set()
    for edge in edges:
        require(set(edge) == {'from','to','type','claim','sources'}, 'Invalid edge fields')
        triple = edge['from'], edge['type'], edge['to']
        require(triple[0] in ids and triple[2] in ids and triple[0] != triple[2], f'Invalid endpoint: {triple}')
        require(triple not in triples and triple[1] in EDITION['predicates'], f'Invalid or duplicate predicate: {triple}')
        require(isinstance(edge['claim'], str) and edge['claim'].strip(), f'Missing edge claim: {triple}')
        triples.add(triple)
        validate_citations(edge['sources'])
    return nodes, edges


def citation_links(src):
    path = quote(src['path'], safe='/')
    title = src['label']
    url = f'{REPO}/blob/{PIN}/{path}'
    if 'lines' in src:
        lo, hi = src['lines']
        url += f'#L{lo}' + (f'-L{hi}' if hi != lo else '')
        label = f'{title} · L{lo}' + (f'–{hi}' if hi != lo else '')
    elif 'pages' in src:
        lo, hi = src['pages']
        url = f'https://raw.githubusercontent.com/Relative0/Correspondence_Matrices/{PIN}/{path}#page={lo}'
        label = f'{title} · p. {lo}' if lo == hi else f'{title} · pp. {lo}–{hi}'
    else:
        label = f"{title} · {src['member']}"
    links = [{'label': label, 'url': url}]
    if 'live' in src:
        live = '../../' + quote(src['live'], safe='/#')
        if 'pages' in src and src['live'].lower().endswith('.pdf'):
            live += f"#page={src['pages'][0]}"
        links.append({'label': 'Download ZIP' if 'member' in src else 'Published source', 'url': live})
    return links


def anchor(label, url):
    return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>'


def sources(refs):
    return '<span class="atlas-sources">' + ' · '.join(
        anchor(link['label'], link['url']) for src in refs for link in citation_links(src)) + '</span>'


def coverage_table():
    ledger = json.loads((HERE / 'coverage.json').read_bytes())
    require(ledger['revision'] == PIN, 'Coverage ledger has the wrong revision')
    totals = ledger['totals']
    rows = []
    classes = sorted(totals['tree_dispositions'])
    for domain, counts in totals['tree_domains'].items():
        cells = ''.join(f'<td>{counts.get(status, 0):,}</td>' for status in classes)
        rows.append('<tr><th scope="row">' + escape(domain) + '</th>' + cells + '</tr>')
    headers = ''.join(f'<th scope="col">{escape(status.capitalize())}</th>' for status in classes)
    return (f'<p>At the source pin the repository contained {totals["tree_blobs"]:,} files. '
            f'The path ledger names {totals["selected_paths"]:,} selected paths. '
            f'{totals["cited_paths"]:,} supply evidence for Atlas claims or relationships. '
            f'The signed-out crawl checked {totals["live_urls"]:,} page and download routes, plus the homepage directory alias.</p>'
            '<details><summary>Repository coverage by domain</summary><div class="atlas-table"><table>'
            '<caption>Files at the cited revision, counted once per path</caption>'
            '<thead><tr><th scope="col">Domain</th>' + headers + '</tr></thead><tbody>'
            + ''.join(rows) + '</tbody></table></div></details>')


def source_groups():
    ledger = json.loads((HERE/'coverage.json').read_bytes())
    def pinned(path):
        return anchor(path, f'{REPO}/blob/{PIN}/' + quote(path, safe='/'))

    related = []
    for family in ledger['related_sources']:
        links = ''.join('<li>' + pinned(p) + '</li>' for p in family['paths'])
        related.append('<article class="atlas-entry"><h3>' + escape(family['title']) + '</h3><p>'
                       + escape(family['note']) + '</p><ul>' + links + '</ul></article>')
    archive_matches = ''.join('<li>' + pinned(item['archive']) + ' · <code>' + escape(item['member'])
                              + '</code> matches ' + pinned(item['matches']) + '.</li>'
                              for item in ledger['archive_matches'])
    groups = []
    for item in sorted(ledger['duplicate_groups'], key=lambda g: (-len(g['copies']), g['canonical'])):
        copies = ''.join('<li>' + pinned(p) + '</li>' for p in item['copies'])
        groups.append('<details class="atlas-entry"><summary>' + escape(item['canonical'])
                      + f" ({1 + len(item['copies'])} paths)</summary><p>Canonical copy: "
                      + pinned(item['canonical']) + '</p><ul>' + copies + '</ul></details>')
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Source editions and duplicate files · Correspondence Matrices Atlas</title><link rel="stylesheet" href="atlas-ui.css"></head>
<body><main class="atlas-shell"><header class="atlas-header"><a href="index.html#about">Back to Atlas coverage</a>
<h1>Source editions and duplicate files</h1><p>Use these groups to locate a paper, a revision or an archived copy of a result.</p></header>
<h2>Related editions and evidence</h2>{''.join(related)}
<section class="atlas-chapter"><h2>Verified archive members</h2><ul>{archive_matches}</ul><h2>Byte-identical files</h2><p>Each group shares one Git blob at the evidence revision. Additional copies supply no independent trial. When archive snapshots differ from the maintained file, the ledger records that difference.</p>
{''.join(groups)}</section><a href="coverage.json">Download the path ledger</a></main></body></html>'''


def render(nodes, edges):
    by_id = {n['id']: n for n in nodes}

    def entry(key):
        return anchor(by_id[key]['title'], '#entry-' + key)

    def claim_html(claim):
        body = escape(claim['text'])
        if claim.get('format') == 'command':
            body = '<pre class="atlas-command"><code>' + body + '</code></pre>'
        else:
            body = '<p>' + body + '</p>'
        return body + sources(claim['sources'])

    def entry_html(n):
        key = n['id']
        claims = ''.join(claim_html(c) for c in n['claims'])
        relations = []
        for edge in edges:
            if key in (edge['from'], edge['to']):
                relation = entry(edge['from']) + ' ' + escape(edge['type'].replace('-', ' ')) + ' ' + entry(edge['to'])
                relations.append('<li>' + relation + '. ' + escape(edge['claim']) + ' ' + sources(edge['sources']) + '</li>')
        aliases = ', '.join(n['aliases'])
        return f'''<article id="entry-{key}" class="atlas-entry" tabindex="-1">
<p class="atlas-meta">{escape(n['type'])}</p><h3>{escape(n['title'])}</h3>
<p class="atlas-meta">Also indexed as {escape(aliases)}</p>{claims}
<details><summary>Relationships ({len(relations)})</summary><ul>{''.join(relations)}</ul></details>
<p class="graph-link">{anchor('Explore in graph', '#graph-' + key)}</p></article>'''

    chapters = []
    for group, desc in EDITION['chapters'].items():
        subset = [n for n in nodes if n['group'] == group]
        chapters.append(f'<section id="chapter-{group.lower()}" class="atlas-chapter"><h2>{escape(group)}</h2><p>{escape(desc)}</p>'
                        + '<details><summary>Jump to an entry</summary><ul>'
                        + ''.join('<li>' + entry(n['id']) + '</li>' for n in subset) + '</ul></details>'
                        + ''.join(entry_html(n) for n in subset) + '</section>')
    reading_paths = ''.join('<p>' + entry(item['id']) + '<br>' + escape(item['guide']) + '</p>'
                            for item in EDITION['reading_paths'])
    graph = {
        'nodes': [{**{k:v for k,v in n.items() if k != 'claims'}, 'summary':' '.join(c['text'] for c in n['claims'] if c.get('format') != 'command')} for n in nodes],
        'edges': [{**e,'sources':[link for src in e['sources'] for link in citation_links(src)]} for e in edges]
    }
    payload = json.dumps(graph, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    nav = ''.join(anchor(group, '#chapter-' + group.lower()) for group in EDITION['chapters'])
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Atlas / Knowledge Graph · Correspondence Matrices</title>
<meta name="description" content="Explore correspondence matrices, implementations and measured results, with evidence for each relationship.">
<link rel="stylesheet" href="atlas-ui.css"><script defer src="atlas-ui.js"></script>
<noscript><style>.graph-link {{ display:none }}</style></noscript></head><body><main class="atlas-shell">
<header class="atlas-header"><a href="../../index.html">Correspondence Matrices home</a>
<p class="atlas-meta">Research field guide · Edition {EDITION['edition']}</p><h1>Atlas / Knowledge Graph</h1>
<p>Look up a Boolean operator, trace it into code, or check what a benchmark actually timed. Each relationship leads to the passage or trial record that supports it.</p>
<nav class="atlas-nav" aria-label="Atlas sections"><a class="graph-link" href="#atlas-graph">Knowledge graph</a>{nav}<a href="#about">Sources and coverage</a></nav></header>
<section aria-labelledby="start-here"><h2 id="start-here">New in this edition</h2>
<div class="atlas-paths">{reading_paths}</div></section>
<section id="atlas-graph" data-default-node="correspondence-matrix" hidden></section>
<noscript><p>Browse the four chapters below. Each entry includes its claims, relationships and evidence.</p></noscript>
{''.join(chapters)}
<section id="about" class="atlas-chapter"><h2>Sources and coverage</h2>
<p>This edition contains {len(nodes)} entries and {len(edges)} directional relationships. The Atlas indexes selected public mathematical, implementation and benchmark evidence. Reproduction labels describe the work reported by the cited source. Editorial comparisons carry their own label. Branch-only proposals and material outside this scope are excluded.</p>
{coverage_table()}
<p>Exact source links refer to public revision {anchor(PIN[:12], REPO+'/tree/'+PIN)}. Published-source links follow the current Pages version. A source ZIP citation names the member to inspect.</p>
<p>{anchor('Source editions and duplicate files', 'sources.html')} · {anchor('Coverage ledger', 'coverage.json')} · {anchor('Registry and maintenance guide', 'maintenance.html')}</p></section>
</main><script type="application/json" id="atlas-graph-data">{payload}</script></body></html>
'''


class LinkIndex(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.links = set(), []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a:
            require(a['id'] not in self.ids, 'Duplicate HTML ID: ' + a['id'])
            self.ids.add(a['id'])
        if tag in {'a','link','script'}:
            self.links.extend(a[k] for k in ('href','src') if k in a)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='compare all outputs without writing')
    args = parser.parse_args()
    nodes, edges = registry()
    page = render(nodes, edges)
    products = {'index.html': page.encode(), 'sources.html': source_groups().encode(), 'maintenance.html': (HERE/'maintenance.html').read_bytes()}
    for name in ('atlas-ui.js', 'atlas-ui.css'):
        products[name] = (ASSETS/name).read_bytes()
    # Only reviewed coverage metadata is exported; no benchmark data is copied.
    products['coverage.json'] = (HERE/'coverage.json').read_bytes()
    for name in ('index.html','sources.html','maintenance.html'):
        index = LinkIndex()
        index.feed(products[name].decode('utf-8'))
        for link in index.links:
            if link.startswith('#graph-'):
                require(any(n['id'] == link[7:] for n in nodes), 'Unknown graph link '+link)
            elif link.startswith('#'):
                require(link[1:] in index.ids, 'Unknown HTML anchor '+link)
            elif not urlsplit(link).scheme:
                dest = (OUTPUT / urlsplit(link).path).resolve()
                require(dest.is_relative_to(SITE) and (dest.is_file() or dest.parent == OUTPUT and dest.name in products), 'Missing local link '+link)
    if OUTPUT.exists():
        extras = {p.name for p in OUTPUT.iterdir()} - products.keys()
        require(not extras, f'Unexpected Atlas output(s): {sorted(extras)}')
        require(not any(p.is_symlink() for p in OUTPUT.iterdir()), 'Unexpected symlink in Atlas output')
    if not args.check:
        OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, data in products.items():
        path = OUTPUT / name
        if args.check:
            require(path.is_file() and path.read_bytes() == data, f'Stale Atlas output: {name}. Run python3 atlas/build.py')
        else:
            path.write_bytes(data)
    print(f'{len(nodes)} entries, {len(edges)} edges, {sum(len(n["claims"]) for n in nodes)} claims. Pin {PIN}. {len(products)} outputs.')


if __name__ == '__main__':
    main()
