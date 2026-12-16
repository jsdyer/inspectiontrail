import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from toronto import normalize,REQUIRED,read_export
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

    def test_city_file_size_and_record_width(self):
        import csv, io
        stream=io.StringIO(newline='')
        writer=csv.DictWriter(stream,fieldnames=sorted(REQUIRED))
        writer.writeheader()
        writer.writerow(row(typeDesc="First, second\nthird"))
        short=stream.getvalue().encode('utf-8-sig')
        writer.writerow(row('two'))
        whole=stream.getvalue().encode('utf-8-sig')
        source={'size':len(whole)}
        rows=read_export(whole,source)
        self.assertEqual(rows[0]['typeDesc'],"First, second\nthird")
        self.assertEqual(len(normalize(rows)[0]['groups'][0]['observations']),2)
        with self.assertRaisesRegex(ValueError, 'size'):
            read_export(short,source)
        for bad in (whole.replace(b'estId',b'address',1),
                    whole+b'short,row\n',whole.rstrip()+b',extra\n'):
            with self.assertRaises(ValueError):
                read_export(bad,{'size':len(bad)})

    def test_schema_loss_or_duplicate_rows_fail_closed(self):
        broken=row();del broken['severity']
        with self.assertRaises(ValueError):normalize([broken])
        with self.assertRaises(ValueError):normalize([row(),row()])

    def test_rows_keep_source_name_changes_and_link_only_distinct_dates(self):
        from toronto_pages import repeat_link
        rows=[row(),row('two',estName='Former',address='456 Example Street',inspectionStatus='Conditional Pass')]
        report=normalize(rows)[0]
        self.assertEqual(repeat_link(report),{})
        other=report['groups'][1]['observations'][0]
        self.assertEqual(other['sourceName'],'Former')
        self.assertEqual(other['sourceAddress'],'456 Example Street')
        self.assertNotIn('sourceName',report['groups'][0]['observations'][0])
        rows.append(row('three',inspectionDate='2025-12-31',typeDesc=' RECORDED  finding '))
        self.assertEqual(repeat_link(normalize(rows)[0]),{'repeat':'one'})
        self.assertFalse(repeat_link(normalize([row(typeDesc='No infractions observed'),row('other',inspectionDate='2025-12-31',typeDesc='No infractions observed')])[0]))
