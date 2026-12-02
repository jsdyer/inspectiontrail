from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from nova_scotia_pages import history_view, selected_histories


class DatebookTests(unittest.TestCase):
    def test_duplicate_dates_are_separate_source_entries(self):
        report = {'id': '77', 'name': 'Cafe & Bakery', 'address': '1 Example Street',
                  'inspections': [{'date': '1 May, 2026', 'findings': []},
                                  {'date': '1 May, 2026', 'findings': [{'status': 'example'}]}]}
        capture = {'query': {'q': 'Cafe'}, 'reports': {'77': report}}
        self.assertEqual(len(selected_histories({'captures': [capture, capture]})), 1)
        page = history_view(report, capture)
        self.assertIn('May 2026, 2 report entries', page)
        self.assertIn('entry=0', page)
        self.assertIn('entry=1', page)
        self.assertIn('Cafe &amp; Bakery', page)
        self.assertIn('0 finding rows', page)

    def test_empty_and_unknown_dates_keep_the_full_history_link(self):
        report = {'id': '88', 'name': 'Another Cafe', 'address': '', 'inspections': []}
        capture = {'query': {'mode': 'search'}}
        self.assertIn('No dated entries', history_view(report, capture))
        report['inspections'] = [{'date': 'Date not recorded', 'findings': []}]
        html = history_view(report, capture)
        self.assertIn('Other source dates', html)
        self.assertIn('Date not recorded', html)
        self.assertIn('q=Another+Cafe', html)
