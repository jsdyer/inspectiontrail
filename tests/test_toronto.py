import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from toronto import normalize,REQUIRED
from toronto_pages import display_address

def row(uid='one',**changes):
    return dict.fromkeys(REQUIRED,'')|{'unique_id':uid,'estId':'001ABC','estName':'Example café','address':'123 Example Street','inspectionDate':'2026-01-01','inspectionStatus':'Pass','typeDesc':'Recorded finding','OutcomeDesc':'None'}|changes

class TorontoTests(unittest.TestCase):
    def test_only_missing_unit_placeholder_is_omitted(self):
        self.assertEqual(display_address('1810 DANFORTH AVE None M4C 1H8'), '1810 DANFORTH AVE M4C 1H8')
        self.assertEqual(display_address('12 None Street'), '12 None Street')
        self.assertEqual(display_address('12 Example Ave Unit 3 M4C 1H8'), '12 Example Ave Unit 3 M4C 1H8')

    def test_same_day_statuses_and_all_findings_are_retained(self):
        data=normalize([row(),row('two',typeDesc='Second finding'),row('three',inspectionStatus='Conditional Pass'),row('four',inspectionDate='2025-01-01',inspectionStatus='Closed')])
        self.assertEqual(data[0]['latest_statuses'],['Conditional Pass','Pass'])
        self.assertEqual(len(data[0]['groups']),3)
        self.assertEqual(sum(len(g['observations'])for g in data[0]['groups']),4)
        self.assertEqual(data[0]['groups'][0]['observations'][0]['OutcomeDesc'],'')

    def test_new_establishment_and_unfamiliar_source_status_survive(self):
        data=normalize([row(),row('two',estId='New999',inspectionStatus='New publisher wording')])
        self.assertEqual(len(data),2)
        self.assertEqual(data[1]['latest_statuses'],['New publisher wording'])

    def test_schema_loss_or_duplicate_rows_fail_closed(self):
        broken=row();del broken['severity']
        with self.assertRaises(ValueError):normalize([broken])
        with self.assertRaises(ValueError):normalize([row(),row()])
