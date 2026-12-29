"""Offline negative controls for the publication gate. Run from the repository root."""
import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import build


class RegistryChecks(unittest.TestCase):
    def setUp(self):
        with (build.HERE / 'foundations.json').open(encoding='utf-8') as stream:
            source = json.load(stream)
        edge = source['edges'][0]
        included = {edge['from'], edge['to']}
        self.fixture = {
            'nodes': [n for n in source['nodes'] if n['id'] in included],
            'edges': [edge],
        }

    def validate(self, data, **edition_changes):
        with TemporaryDirectory() as directory:
            target = Path(directory)
            (target/'fixture.json').write_text(json.dumps(data), encoding='utf-8')
            edition = {**build.EDITION, 'registries': ['fixture.json'], **edition_changes}
            with patch.object(build, 'HERE', target), patch.object(build, 'EDITION', edition):
                return build.registry()

    def test_valid_pair(self):
        nodes, edges = self.validate(self.fixture)
        self.assertEqual((len(nodes), len(edges)), (2, 1))

    def test_missing_or_repeated_endpoint(self):
        edge = self.fixture['edges'][0]
        edge['to'] = 'missing-entry'
        with self.assertRaisesRegex(ValueError, 'endpoint'):
            self.validate(self.fixture)
        edge['to'] = edge['from']
        with self.assertRaisesRegex(ValueError, 'endpoint'):
            self.validate(self.fixture)

    def test_duplicate_id_and_edge(self):
        data = copy.deepcopy(self.fixture)
        data['nodes'].append(data['nodes'][0])
        with self.assertRaisesRegex(ValueError, 'ID'):
            self.validate(data)
        self.fixture['edges'] *= 2
        with self.assertRaisesRegex(ValueError, 'duplicate predicate'):
            self.validate(self.fixture)

    def test_ambiguous_alias(self):
        first, second = self.fixture['nodes']
        second['aliases'].append(first['title'])
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            self.validate(self.fixture)

    def test_unpinned_schema_and_unknown_predicate(self):
        with self.assertRaisesRegex(ValueError, 'edition'):
            self.validate(self.fixture, schema=99)
        self.fixture['edges'][0]['type'] = 'appears-near'
        with self.assertRaisesRegex(ValueError, 'predicate'):
            self.validate(self.fixture)

    def test_locator_and_source_requirement(self):
        edge = self.fixture['edges'][0]
        edge['sources'][0]['lines'] = [999999, 1000000]
        with self.assertRaisesRegex(ValueError, 'line range'):
            self.validate(self.fixture)
        edge['sources'] = []
        with self.assertRaisesRegex(ValueError, 'needs a source'):
            self.validate(self.fixture)

    def test_pdf_ranges_match_reviewed_edition(self):
        path = 'docs/CM-Comparisons-Draft.pdf'
        valid = {'path': path, 'pages': [6, 8], 'label': 'AND in the comparison deck'}
        build.validate_citations([valid])
        self.assertTrue(build.citation_links(valid)[0]['url'].endswith('#page=6'))
        with self.assertRaisesRegex(ValueError, 'PDF page range'):
            build.validate_citations([{**valid, 'pages': [63, 64]}])
        with self.assertRaisesRegex(ValueError, 'exact locator'):
            build.validate_citations([{**valid, 'lines': [1, 2]}])

    def test_unknown_claim_format(self):
        self.fixture['nodes'][0]['claims'][0]['format'] = 'html'
        with self.assertRaisesRegex(ValueError, 'invalid claim'):
            self.validate(self.fixture)

    def test_public_anchor(self):
        self.fixture['edges'][0]['sources'][0]['live'] = 'applied-benchmarks.html#missing-atlas-test-fragment'
        with self.assertRaisesRegex(ValueError, 'Missing live anchor'):
            self.validate(self.fixture)


if __name__ == '__main__':
    unittest.main()
