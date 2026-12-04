import json
from pathlib import Path
import sys
import tempfile
import unittest
from urllib.parse import parse_qs,urlsplit
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from surrey import normalize,layer,refresh,LAYERS
from surrey_pages import build_surrey

place=dict(TRACKINGNUMBER='ABC-123   ',NAME='Example & co',PHYSICALADDRESS='1 Example St',PHYSICALCITY='Surrey')
visit=dict(TRACKINGNUMBER='ABC-123',INSPECTIONDATE=20240506,INSPTYPE='Routine',NUMCRITICAL=0,
           NUMNONCRITICAL=1,VIOLLUMP='Source wording',HAZARDRATING=None,ObjectId=7)


class SurreyTests(unittest.TestCase):
    def test_unique_join_and_distinct_rows(self):
        blank={k:None for k in visit}
        blank['ObjectId']=12
        records,counts=normalize([place,place,dict(place,TRACKINGNUMBER='XYZ')],
            [visit,dict(visit,ObjectId=8),dict(visit,ObjectId=9,TRACKINGNUMBER='ABSENT'),blank])
        self.assertEqual(counts['record_count'],3)
        self.assertEqual(counts['matched_ids'],1)
        self.assertEqual(counts['directory_ids'],2)
        self.assertEqual(counts['report_ids'],2)
        self.assertEqual(counts['blank_rows'],1)
        self.assertEqual(counts['unassigned_rows'],1)
        self.assertEqual(len(records[0]['visits']),2)
        self.assertEqual(records[1]['name'],'')
        self.assertEqual(records[2]['visits'],[])
        ambiguous,counts=normalize([place,dict(place,NAME='Another operator')],[visit])
        self.assertEqual(ambiguous[0]['name'],'')
        self.assertEqual(counts['ambiguous_ids'],1)
        with self.assertRaises(ValueError):
            normalize([place],[dict(visit,INSPECTIONDATE=20260231)])

    def test_pages_and_source_changes(self):
        def request(url):
            p=parse_qs(urlsplit(url).query)
            if 'returnCountOnly' in p:return {'count':2}
            if 'resultOffset' in p:return {'features':[{'attributes':{'id':int(p['resultOffset'][0])}}]}
            return {'editingInfo':{'dataLastEditDate':1},'objectIdField':'id','maxRecordCount':1}
        self.assertEqual(layer('Restaurants',request)[1],[{'id':0},{'id':1}])
        def duplicate(url):
            return request(url.replace('resultOffset=1','resultOffset=0'))
        with self.assertRaises(ValueError):
            layer('Restaurants',duplicate)

    def test_failed_download_retains_check_and_new_street_builds(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            data=root/'data'
            data.mkdir()
            (root/'index.html').write_text('<!-- surrey-credit -->')
            (data/'latest.json').write_text('{"captures":[]}')
            (root/'config.json').write_text(json.dumps(dict(surrey_streets=[dict(slug='example',label='Example',query='Example')])))
            refresh(root,lambda name:('2024-05-08',[place] if name==LAYERS[0] else [visit]))
            old=json.loads((data/'surrey-status.json').read_text())
            refresh(root,lambda name:('2024-05-08',[]))
            new=json.loads((data/'surrey-status.json').read_text())
            self.assertTrue(new['retained'])
            self.assertEqual(new['checked_at'],old['checked_at'])
            build_surrey(root,dict(id='inspectiontrail',url='/inspectiontrail/',source='https://github.com/jsdyer/inspectiontrail'))
            page=(root/'guides/surrey-example/index.html').read_text()
            self.assertIn('Example &amp; co',page)
            self.assertIn('latest check failed',page)
            self.assertIn('jurisdiction=SU&amp;id=ABC-123',page)
