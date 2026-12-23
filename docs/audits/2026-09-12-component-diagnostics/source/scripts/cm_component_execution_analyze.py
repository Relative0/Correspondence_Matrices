"""Verify every retained output before summarizing the frozen paired study."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import statistics


def read(path):
    return json.loads(path.read_bytes())


def verify_journal(path, cell, expected, method, limits):
    records = []
    raw = path.read_bytes() if path.exists() else b''
    lines = raw.splitlines(keepends=True)
    truncated = False
    for i, line in enumerate(lines):
        try:
            records.append(json.loads(line))
        except ValueError:
            if cell['status'] != 'timeout' or i != len(lines)-1 or line.endswith(b'\n'):
                raise ValueError('invalid query journal')
            truncated = True
    sequence = [(phase, i) for phase in ('cold', 'warm') for i in range(8)]
    completed = []
    refusal = None
    position = 0
    pending = None
    for row in records:
        key = (row['phase'], row['context_index'])
        if position >= len(sequence) or key != sequence[position] or refusal is not None:
            raise ValueError('query journal order or duplicate')
        if row['status'] == 'started':
            if pending is not None:
                raise ValueError('duplicate start')
            pending = key
            continue
        if pending != key:
            raise ValueError('query result without start')
        pending = None
        if row['status'] == 'complete':
            check = expected[row['context_index']]
            if row['value'] != check['value'] or row['expected'] != check:
                raise ValueError('completed exact value or oracle identity disagrees')
            completed.append(row)
            position += 1
        elif row['status'] == 'refused':
            refusal = row
        else:
            raise ValueError('query mismatch or unsupported journal status')
        stats = row.get('stats')
        if stats is not None:
            if stats['cache_entries'] > limits['max_cache_entries'] or stats['cache_literals'] > limits['max_cache_literals']:
                raise ValueError('cache bound exceeded')
            if method != 'original':
                if stats['status'] != row['status'] or sum(stats['phase_work'].values()) != stats['work']:
                    raise ValueError('diagnostic work or status inconsistent')
                if stats['diagnostics_enabled']:
                    if stats['unattributed_ns'] < 0 or sum(stats['phase_ns'].values()) + stats['unattributed_ns'] != stats['elapsed_ns']:
                        raise ValueError('exclusive phase timing inconsistent')
    if cell['status'] == 'complete':
        if len(completed) != 16 or pending is not None or refusal is not None or truncated:
            raise ValueError('complete cell has incomplete journal')
        cold = [r for r in completed if r['phase'] == 'cold']
        warm = [r for r in completed if r['phase'] == 'warm']
        if cell['values'] != [r['value'] for r in cold]:
            raise ValueError('cell values disagree with journal')
        if sum(r['elapsed_ns'] for r in cold) != cell['query_ns'] or sum(r['elapsed_ns'] for r in warm) != cell['warm_ns']:
            raise ValueError('call timing disagrees with journal')
        if cell['total_ns'] != cell['setup_ns'] + cell['query_ns'] + cell['cleanup_ns']:
            raise ValueError('cell timing definition violated')
    elif cell['status'] == 'refused':
        if refusal is None or cell['reason'] != refusal['reason'] or pending is not None:
            raise ValueError('refusal reason disagrees with journal')
    elif cell['status'] not in ('timeout', 'failed'):
        raise ValueError('unsupported cell status')
    return dict(completed=completed, refusal=refusal, trailing_partial_record=truncated)


def analyze(protocol_path, directory):
    protocol = read(protocol_path)
    rows = read(directory / 'RESULTS.json')
    if len(rows) != len(protocol['schedule']) or len(rows) != 180:
        raise ValueError('incomplete paired schedule')
    if read(directory / 'RUNTIME.json')['protocol_sha256'] != hashlib.sha256(protocol_path.read_bytes()).hexdigest():
        raise ValueError('runtime protocol binding disagrees')
    bound = {(c['kind'], c['id']): c['expected'] for c in protocol['cases']}
    groups = defaultdict(list)
    journals = []
    phases = defaultdict(Counter)
    visits = defaultdict(Counter)
    for i, (row, scheduled) in enumerate(zip(rows, protocol['schedule'])):
        if {k: row[k] for k in scheduled} != scheduled:
            raise ValueError('cell schedule identity')
        journal = verify_journal(directory / f'{i:03d}.jsonl', row, bound[row['kind'], row['case']],
                                 row['method'], protocol['limits'])
        journals.append(journal)
        groups[row['method']].append((row, journal))
        # First cold request only: comparable diagnostic work even for resource refusals.
        first = next((q for q in journal['completed'] if q['phase'] == 'cold' and q['context_index'] == 0), None)
        if first is None and journal['refusal'] and journal['refusal']['context_index'] == 0:
            first = journal['refusal']
        if first and (first.get('stats') or {}).get('diagnostics_enabled'):
            stats = first['stats']
            phases[row['method']].update(stats['phase_ns'])
            phases[row['method']]['unattributed'] += stats['unattributed_ns']
            visits[row['method']].update({k: stats[k] for k in ('condition_literal_visits', 'condition_reduction_visits')})
    arms = {}
    for method, cells in groups.items():
        by_case = defaultdict(list)
        for row, journal in cells:
            by_case[row['case']].append(row)
        arms[method] = dict(
            cell_statuses=dict(Counter(row['status'] for row, _ in cells)),
            completed_cases=[case for case, values in by_case.items() if len(values) == 3 and all(v['status'] == 'complete' for v in values)],
            completed_cold_queries=sum(q['phase'] == 'cold' for _, j in cells for q in j['completed']),
            completed_warm_queries=sum(q['phase'] == 'warm' for _, j in cells for q in j['completed']),
            refusal_reasons=dict(Counter(j['refusal']['reason'] for _, j in cells if j['refusal'])),
            all_cell_parent_wall_s=sum(row['parent_wall_ns'] for row, _ in cells) / 1e9,
            median_parent_wall_ms_by_status={status: statistics.median(row['parent_wall_ns'] / 1e6 for row, _ in cells if row['status'] == status)
                                            for status in sorted({row['status'] for row, _ in cells})})
    comparisons = []
    by_key = {(r['kind'], r['case'], r['repeat'], r['method']): r for r in rows}
    for case in protocol['cases']:
        for left, right in [('original', 'candidate'), ('instrumented_reference', 'candidate_diagnostics'),
                            ('candidate', 'candidate_diagnostics')]:
            pairs = [(by_key[case['kind'], case['id'], repeat, left], by_key[case['kind'], case['id'], repeat, right]) for repeat in range(3)]
            if not all(a['status'] == b['status'] == 'complete' for a, b in pairs):
                continue
            comparisons.append(dict(case=case['id'], kind=case['kind'], denominator=left, numerator=right,
                pairs=3, median_call_lifecycle_ratio=statistics.median(b['total_ns'] / a['total_ns'] for a, b in pairs),
                median_parent_wall_ratio=statistics.median(b['parent_wall_ns'] / a['parent_wall_ns'] for a, b in pairs),
                median_peak_rss_ratio=statistics.median(b['peak_rss_bytes'] / a['peak_rss_bytes'] for a, b in pairs),
                denominator_median_call_lifecycle_ms=statistics.median(a['total_ns'] / 1e6 for a, _ in pairs),
                numerator_median_call_lifecycle_ms=statistics.median(b['total_ns'] / 1e6 for _, b in pairs)))
    completed = [q for j in journals for q in j['completed']]
    return dict(status='all_completed_outputs_verified', cells=180,
        completed_query_outputs=len(completed), all_completed_outputs_match_bound_reference=True,
        independently_cross_checked_outputs=sum(q['expected']['independently_cross_checked'] for q in completed),
        failed_cells=sum(r['status'] == 'failed' for r in rows),
        retained_partial_journal_records=sum(j['trailing_partial_record'] for j in journals),
        arms=arms, complete_case_comparisons=comparisons,
        first_cold_query_phase_ns={k: dict(v) for k, v in phases.items()},
        first_cold_query_condition_visits={k: dict(v) for k, v in visits.items()},
        interpretation='Same exposed development cases on one host; ratios below one favor numerator. Only mutually complete cells enter speed ratios. All refusals and their parent wall time remain in arm summaries.',
        production_default_changed=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--protocol', type=Path, required=True)
    parser.add_argument('--results', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = analyze(args.protocol, args.results)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write('\n')
    print(json.dumps({k: result[k] for k in ('status', 'cells', 'completed_query_outputs', 'failed_cells')}))
