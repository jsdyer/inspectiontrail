import csv, io, json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from quebec import FIELDS, DATES, parse, refresh, build_quebec


def fixture():
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=['SOC_CD_LOI', *FIELDS.values(), *DATES.values()])
    writer.writeheader()
    record = {field: field for field in FIELDS.values()}
    record.update({v: '12/03/2026 00:00:00' for v in DATES.values()})
    record['Information_etablissement'] = 'Ancien exploitant'
    for act in ['P-29', 'P-42', 'P-29']:
        writer.writerow(dict(record, SOC_CD_LOI=act))
    return stream.getvalue().encode()


class QuebecTests(unittest.TestCase):
    def test_only_food_rows_keep_duplicates_dates_and_notes(self):
        rows = parse(fixture())
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]['judgment'], '2026-12-03')
        self.assertEqual(rows[0]['note'], 'Ancien exploitant')
        with self.assertRaises(ValueError):
            parse(fixture().replace(b'P-29', b'P-42'))

    def test_failed_attempt_preserves_capture_and_recovery_clears_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'data').mkdir()
            (root/'config.json').write_text('{"quebec_csv":"example"}')
            good = lambda *_a, **_kw: io.BytesIO(fixture())
            refresh(root, good)
            status = root/'data/quebec-status.json'
            original = json.loads(status.read_text())
            refresh(root, lambda *_a, **_kw: io.BytesIO(b'<html>temporary error'))
            retained = json.loads(status.read_text())
            self.assertTrue(retained['retained'])
            self.assertEqual(retained['checked_at'], original['checked_at'])
            refresh(root, good)
            build_quebec(root)
            result = json.loads((root/'data/quebec.json').read_text())
            self.assertFalse(result['retained'])
            self.assertEqual(result['rows'], parse(fixture()))
