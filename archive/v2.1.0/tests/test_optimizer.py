import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import unittest,itertools,random
from datetime import date
from model import Catalog,Meeting,Section,Preferences,load_catalog
from optimizer import solve,scoring,make_groups,overlap
from checker import check
from timetable import weekly_rows,render

D=date(2026,9,7)
def mt(w=1,start=510,end=560,first=D,last=date(2026,9,21),room=()):return Meeting(w,start,end,first,last,room,('Alice',))
def fixture():
    sections={}
    for i,c in enumerate('ABCD'):
        sections[c]=[Section(c,'L1','LEC',(mt(i+1),),('Alice',)),Section(c,'L2','LEC',(mt(i+1,900,950),),('Bob',))]
    return Catalog({c:{'credits':3,'name':c} for c in sections},sections,{c:{'LEC'} for c in sections},[])

class Tests(unittest.TestCase):
    def test_full_enumeration(self):
        cat=fixture();rng=random.Random(8)
        for _ in range(25):
            p=Preferences(rng.randrange(6),{1:rng.randrange(6),2:rng.randrange(6)},{'A':{'Alice':rng.randrange(6)}})
            groups=make_groups(cat,list('ABCD'),p);scores,base,_=scoring(groups,p)
            exact=sorted([base+sum(scores[s] for s in combo) for combo in itertools.product(*groups) if check(cat,list('ABCD'),[(s.course,s.code) for s in combo],p)['passed']],reverse=True)[:3]
            result=solve(cat,list('ABCD'),p)
            self.assertEqual(result.status,'optimal')
            for a,b in zip(exact,[s['score'] for s in result.solutions]):self.assertAlmostEqual(a,b)
    def test_early_reversal(self):
        cat=fixture()
        for rating,wanted in [(0,'L2'),(5,'L1')]:
            r=solve(cat,list('ABCD'),Preferences(early=rating))
            self.assertTrue(all(s==wanted for _,s in r.solutions[0]['selections']))
    def test_teacher(self):
        r=solve(fixture(),list('ABCD'),Preferences(teachers={'A':{'Bob':5}}))
        self.assertIn(('A','L2'),r.solutions[0]['selections'])
    def test_day_preference(self):
        cat=fixture();s=cat.sections['A'][1]
        cat.sections['A'][1]=Section('A','L2','LEC',(mt(5,900,950),),s.teachers)
        for rating,wanted in [(0,'L2'),(5,'L1')]:
            r=solve(cat,list('ABCD'),Preferences(weekdays={1:rating}))
            self.assertIn(('A',wanted),r.solutions[0]['selections'])
    def test_hard_ban(self):
        p=Preferences(early=5,ban_early=True)
        r=solve(fixture(),list('ABCD'),p)
        self.assertTrue(check(fixture(),list('ABCD'),r.solutions[0]['selections'],p)['passed'])
        self.assertTrue(all(s=='L2' for _,s in r.solutions[0]['selections']))
    def test_infeasible(self):
        self.assertEqual(solve(fixture(),list('ABCD'),Preferences(banned_days=(1,))).status,'infeasible')
    def test_timeout(self):
        self.assertEqual(solve(fixture(),list('ABCD'),Preferences(),timeout=0).status,'timeout_no_solution')
    def test_credit(self):
        self.assertEqual(solve(fixture(),['A'],Preferences()).status,'invalid')
    def test_unknown_teacher(self):
        self.assertEqual(solve(fixture(),list('ABCD'),Preferences(teachers={'A':{'Wrong':5}})).status,'invalid')
    def test_dates_and_adjacency(self):
        self.assertFalse(overlap(mt(),mt(start=560,end=600)))
        self.assertFalse(overlap(mt(last=D),mt(first=date(2026,9,14))))
        self.assertTrue(overlap(mt(),mt(start=550,end=600)))
        # Date intervals intersect, but contain no shared Monday.
        self.assertFalse(overlap(mt(last=date(2026,9,9)),mt(first=date(2026,9,8))))
    def test_independent_rejection(self):
        cat=fixture();cat.sections['B'][0]=Section('B','L1','LEC',(mt(),),('Alice',))
        r=check(cat,list('ABCD'),[(c,'L1') for c in 'ABCD'],Preferences())
        self.assertFalse(r['passed']);self.assertTrue(any('conflict' in x.lower() for x in r['errors']))
    def test_components(self):
        r=check(fixture(),list('ABCD'),[('A','L1'),('A','L2'),('B','L1'),('C','L1')],Preferences())
        self.assertFalse(r['passed'])
    def test_real_database(self):
        cat=load_catalog();self.assertEqual(cat.required['CHI1000'],{'LEC'})
        codes=['AIE1001','AIE1901','MAT1001','ENG1001','CHI1000','PED1113']
        r=solve(cat,codes,Preferences(early=0,weekdays={5:0}),timeout=15)
        self.assertTrue(r.solutions,r)
        for sol in r.solutions:self.assertTrue(check(cat,codes,sol['selections'],Preferences(early=0,weekdays={5:0}))['passed'])
    def test_full_database_default(self):
        from model import DB
        self.assertEqual(DB.name, 'term1_2026_2027.sqlite')
        cat=load_catalog()
        self.assertGreater(len(cat.courses), 34)
        self.assertEqual(cat.required['CHI1000'], {'LEC'})
        # Expanded subject requirements must use the same codes as sections.
        self.assertEqual(cat.required['AIE8201'], {'THE'})
        self.assertEqual(cat.required['AIR5050'], {'PRA'})

    def test_unscheduled_sections_remain_unavailable(self):
        cat=load_catalog()
        # A thesis course is listed, but its unknown meeting times cannot be scheduled.
        self.assertIn('AIE8201', cat.courses)
        self.assertFalse(cat.sections['AIE8201'])
        self.assertEqual(cat.required['AIE8201'], {'THE'})
        self.assertTrue(any(w.startswith('AIE8201 ') for w in cat.warnings))
        result=solve(cat, ['AIE1001','MAT1001','ENG1001','AIE8201'], Preferences())
        self.assertEqual(result.status, 'infeasible')
        # The message must name the missing component rather than blame blocked times.
        self.assertIn('Missing required components', result.errors[0])

    def test_half_point_ratings(self):
        # 2.5 is the neutral midpoint of the 0-5 scale and must be a valid, exactly neutral rating.
        cat=fixture()
        r=solve(cat,list('ABCD'),Preferences(weekdays={1:2.5},teachers={'A':{'Alice':2.5}},early=2.5))
        self.assertEqual(r.status,'optimal')
        p=Preferences(weekdays={1:2.5})
        for sol in r.solutions:self.assertTrue(check(cat,list('ABCD'),sol['selections'],p)['passed'])
        # A neutral weekday rating must not steer the choice between a Monday and a Friday section.
        cat=fixture();s=cat.sections['A'][1]
        cat.sections['A'][1]=Section('A','L2','LEC',(mt(5,900,950),),s.teachers)
        for rating,wanted in [(0.0,'L2'),(2.5,'L1'),(5.0,'L1')]:
            got=solve(cat,list('ABCD'),Preferences(weekdays={1:rating}),top_k=1).solutions[0]['selections']
            self.assertIn(('A',wanted),got)
        # A neutral rating yields the neutral total: base 20*2.5 plus 0 movement, i.e. the default 50.
        neutral=solve(cat,list('ABCD'),Preferences(weekdays={1:2.5}),top_k=1).solutions[0]['score']
        self.assertAlmostEqual(neutral,50.0)

    def test_float_validation(self):
        cat=fixture()
        for bad in (-0.5,5.5,float('nan')):
            self.assertEqual(solve(cat,list('ABCD'),Preferences(early=bad)).status,'invalid')
        self.assertEqual(solve(cat,list('ABCD'),Preferences(weekdays={1:2.5})).status,'optimal')

    def test_neutral_instructor_fallback(self):
        # The neutral 2.5 fallback must be applied once, never divided by the number of instructors.
        cat=fixture()
        cat.sections['A'][0]=Section('A','L1','LEC',(mt(1),),('Alice','Zoe'))
        cat.sections['A'][1]=Section('A','L2','LEC',(mt(1,900,950),),('Bob',))
        r=solve(cat,list('ABCD'),Preferences(teachers={'A':{'Alice':5}}))
        self.assertIn(('A','L1'),r.solutions[0]['selections'])
        self.assertAlmostEqual(r.solutions[0]['breakdown']['Instructor'],100.0)
        # An unrated section of the same rated course earns the neutral midpoint, 20 * 2.5 = 50.
        only_unrated=solve(cat,list('ABCD'),Preferences(teachers={'A':{'Bob':5}})).solutions[0]
        self.assertIn(('A','L2'),only_unrated['selections'])
        self.assertAlmostEqual(only_unrated['breakdown']['Instructor'],100.0)
        # Neutral is exactly the midpoint: rating 2.5 and leaving it unrated give the same score.
        unrated=solve(cat,list('ABCD'),Preferences(teachers={'A':{'Bob':2.5}}),top_k=1).solutions[0]
        self.assertAlmostEqual(unrated['score'],50.0)

    def test_tied_plans_are_distinguishable(self):
        # With no preferences every plan scores 50, but the returned plans differ in sections.
        cat=fixture()
        r=solve(cat,list('ABCD'),Preferences())
        self.assertEqual(r.status,'optimal')
        self.assertEqual(len(r.solutions),3)
        self.assertEqual(len({tuple(s['selections']) for s in r.solutions}),3)
        self.assertEqual(len({s['score'] for s in r.solutions}),1)

    def test_duplicate_rooms_and_render(self):
        cat=load_catalog();s=next(s for s in cat.sections['AIE1901'] if s.code=='S01')
        self.assertEqual(len(s.meetings),1);self.assertEqual(len(s.meetings[0].rooms),2)
        rows=weekly_rows(cat,[('AIE1901','S01')],date(2026,10,26))
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]['Start'],'10:30')
        self.assertEqual(render(rows).count('class="lesson"'),1)
        self.assertFalse(weekly_rows(cat,[('AIE1901','S01')],date(2027,1,4)))

if __name__=='__main__':unittest.main(verbosity=2)
