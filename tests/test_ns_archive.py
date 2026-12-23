import csv
from pathlib import Path
import sys
import unittest
from xml.etree.ElementTree import fromstring

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from ns_archive import FILE, checked, geometry, text_rows


class ArchiveTests(unittest.TestCase):
    def test_columns_and_wrapped_rows(self):
        page = fromstring("""<page>
          <word xMin="63" yMin="12">65000</word>
          <word xMin="200" yMin="12">HIGH</word>
          <word xMin="63" yMin="20">70011</word>
          <word xMin="1129" yMin="20">medium</word></page>""")
        pairs = [('65000', 'Unresolved'), ('70011', 'Medium')]
        self.assertEqual(geometry(page), pairs)
        self.assertEqual(text_rows('65000 - Eating Est. HIGH STREET\n70011 - Pushcart\n   medium\n'), pairs)
        page[-1].set("yMin", "16")
        with self.assertRaises(ValueError):
            geometry(page)

    def test_totals_and_missing_records(self):
        with (ROOT / 'web/data' / FILE).open() as handle:
            rows = checked(list(csv.DictReader(handle)))
        self.assertEqual(sum(int(row['rows']) for row in rows), 6266)
        self.assertEqual(sum(int(row['Unresolved']) for row in rows), 405)
        with self.assertRaises(ValueError):
            checked(rows[:-1])
        rows[0]['Low'] = '0'
        with self.assertRaises(ValueError):
            checked(rows)
