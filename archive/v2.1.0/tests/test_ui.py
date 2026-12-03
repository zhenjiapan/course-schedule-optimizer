"""UI regressions: one preview, persistent manual edits, invalidation, and the v2.0.1 usability fixes.

Dataframes are identified by their columns instead of by position, so adding a panel (such as the plan
comparison) does not silently shift an assertion onto the wrong table.
"""
import sys
from pathlib import Path
from datetime import timedelta
p=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(p))
from streamlit.testing.v1 import AppTest

COURSES=['AIE1001','AIE1901','MAT1001','ENG1001','CHI1000','PED1113']

def frame_with(at,column,exact=False):
    """The single rendered dataframe that has the given column (or exactly these columns)."""
    def match(d):
        cols=list(d.value.columns)
        return cols==[column] if exact else column in cols
    found=[d for d in at.dataframe if match(d)]
    assert len(found)==1,(column,[list(d.value.columns) for d in at.dataframe])
    return found[0]

def has(at,element,text):
    return any(text.lower() in m.value.lower() for m in getattr(at,element))

def preview_ok(at):
    """The timetable preview is rendered and independent validation passed."""
    assert not at.exception,at.exception
    frame_with(at,'Course code')
    assert has(at,'success','Independent validation passed'),[e.value for e in at.error]

at=AppTest.from_file(str(p/'app.py'),default_timeout=60).run()
assert not at.exception
assert at.button(key='generate').disabled

# Fix 1: preference sliders default to the neutral midpoint of a 0-5, 0.5-step scale.
at.multiselect(key='courses').set_value(COURSES).run()
at.multiselect(key='rated_days').set_value([1,2]).run()
for key in ('day_1','day_2'):
    s=next(x for x in at.slider if x.key==key)
    assert s.value==2.5,(key,s.value)
    assert (s.min,s.max,s.step)==(0.0,5.0,0.5),(key,s.min,s.max,s.step)
# Instructor sliders are created only after an instructor is chosen, so rate one to check its default.
at.multiselect(key='teachers_AIE1001').set_value(['Junjie HU']).run()
teacher=next(x for x in at.slider if x.key=='teacher_AIE1001_Junjie HU')
assert teacher.value==2.5,teacher.value
assert (teacher.min,teacher.max,teacher.step)==(0.0,5.0,0.5),(teacher.min,teacher.max,teacher.step)
assert has(at,'caption','2.5 = Neutral')
at.selectbox(key='early_mode').set_value('Avoid where possible').run()

# Fix 2: the class-free metric counts weekdays only.
at.button(key='generate').click().run()
preview_ok(at)
labels=[m.label for m in at.metric]
assert 'Class-free weekdays (Mon–Fri)' in labels,labels
assert 'Class-free days' not in labels

# Fix 4: a plan comparison lists the section chosen by each plan, plus times for differing courses.
compare=frame_with(at,'Score')
assert {'Plan','Score'} <= set(compare.value.columns)
assert len(compare.value)==len(at.radio(key='solution').options),(len(compare.value),at.radio(key='solution').options)
sections=[tuple(r) for r in compare.value[[c for c in compare.value.columns if c not in ('Plan','Score')]].values.tolist()]
assert len(set(sections))==len(sections),'plans must differ in at least one section'
times=frame_with(at,'Differing sections')
assert len(times.value)==len(compare.value)

at.button(key='load_manual').click().run()
assert at.toggle(key='editing').value
preview_ok(at)
week=at.selectbox(key='week').value
at.selectbox(key='week').set_value(week-timedelta(days=7)).run()
preview_ok(at)
manual=next(x for x in at.selectbox if x.key and x.key.startswith('manual_'))
original=manual.value
manual.set_value('— Not selected —').run()
assert len(at.error)>0 and not [d for d in at.dataframe if 'Course code' in list(d.value.columns)]
at.selectbox(key=manual.key).set_value(original).run()
preview_ok(at)
at.toggle(key='editing').set_value(False).run()
frame_with(at,'Course code')

# CSV and JSON export stay available for the recommended plan.
downloads=at.get('download_button')
assert len(downloads)==2,[b.label for b in downloads]

at.radio(key='solution').set_value(1).run()
at.button(key='load_manual').click().run()
preview_ok(at)

# Fix 3: changing the search time invalidates the stored result.
at.number_input(key='timeout').set_value(30).run()
assert has(at,'info','maximum search time'),[i.value for i in at.info]

at.multiselect(key='banned_days').set_value([1,2,3,4,5,6,7]).run()
assert has(at,'info','Regenerate')
at.button(key='generate').click().run()
assert not at.exception and len(at.error)>0
# Fix 5: the infeasible message covers components, conflicts, and hard constraints.
assert has(at,'info','required course component') and has(at,'info','hard constraint'),[i.value for i in at.info]

at.multiselect(key='courses').set_value(['MAT1001']).run()
assert at.button(key='generate').disabled
assert has(at,'warning','credits')
print('PASS: neutral sliders, weekday-only metric, plan comparison, generate, single preview, manual')
print('      persistence, switch plan, timeout invalidation, infeasible message, credits, exports')
