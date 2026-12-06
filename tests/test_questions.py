import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from questions import toronto,surrey,quebec

class Questions(unittest.TestCase):
    def test_dates(self):
        def group(day,status):
            return dict(date='2024-06-0'+str(day),status=status,observations=[])
        c,p='Conditional Pass','Pass'
        t=toronto([dict(groups=[group(3,p),group(1,c),group(1,p),group(3,c)])])
        self.assertEqual([t[k] for k in ('conditional','later','only_pass','two_days','no_later')],[2,1,0,1,1])
        s=surrey([dict(visits=[dict(type='Routine',critical=None,other=2),dict(type='Follow-Up',critical=0,other=2)])])
        self.assertEqual((s['zero'],s['other']),(1,1))
        q=quebec([dict(offence='2024-02-29',published=d) for d in ('2025-02-28','','2023-01-01')])
        self.assertEqual((q['dated'],q['median'],q['year']),(1,365,1))
