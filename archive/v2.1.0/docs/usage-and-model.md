# Course Schedule Optimizer v2.0.1

The application plans course schedules from the bundled semester snapshot. All sections participate regardless of enrollment availability. The adapter treats CHI1000 as Lecture-only, preserving the project correction without altering the original full database.

## Setup and launch

Use Python 3.10 or later. Run from the project root, using the same virtual environment as your editor:

```bash
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py
```

`requirements.txt` lists dependencies and is not an executable Python script.

## Workflow

1. Select courses in the sidebar. Every selected course must be scheduled, and the total must be 12–18 credits.
2. Set time and instructor preferences. Classes starting at 08:30 can be neutral, avoided, preferred, or prohibited. Weekday and instructor sliders use a 0–5 scale in steps of 0.5 and default to the neutral midpoint 2.5, so a slider you never touch expresses no preference. Add recurring blocked periods in the editable table.
3. Generate recommendations and compare up to three plans in one timetable area. A comparison table lists the section each plan selects, and a second table shows the meeting times of the courses the plans disagree on. Plans can share a score and still differ; ties are not ranked further.
4. Load a recommendation into manual editing, or start selecting sections manually. Each change is validated. Turning manual editing off returns to the recommendations without discarding manual selections.
5. Select a teaching week. Expand class details and export the displayed week as CSV or the semester selection as JSON.
6. Changes to courses, preferences, the maximum search time, or database content invalidate previous recommendations. Invalid plans cannot be previewed or exported.

The “Class-free weekdays (Mon–Fri)” metric counts weekday numbers 1–5 only. Saturday and Sunday are not teaching days and are never counted, even when they are free.

The command-line optimizer requires only the Python standard library:

```bash
python3 cli.py examples/request.json > result.json
python3 cli.py --check result.json
python3 -m unittest tests.test_optimizer -v
```

`examples/request.json` is editable. Each blocked interval is `[weekday, start_minute, end_minute]`. For example, `[[3,1080,1260]]` blocks Wednesdays from 18:00 to 21:00. `examples/example_result.json` is a preserved reference output, not a newly generated result.

## Modules

| File | Responsibility |
| --- | --- |
| `model.py` | Read-only database access, input structures, and merging duplicate room records for the same meeting |
| `optimizer.py` | Backtracking and branch-and-bound search for the top three plans |
| `checker.py` | Independent date-by-date validation of components, credits, overlaps, and blocked periods |
| `app.py` | Streamlit workflow and manual section editing |
| `timetable.py` | Date-aware weekly filtering and exact start/end boundary rendering |
| `query_courses.py` | Queries against the full course database without enrollment status fields |
| `cli.py` | Command-line optimization and validation |
| `tests/test_optimizer.py` | Core regression tests |
| `tests/test_ui.py` | Streamlit UI regression checks |

## Scoring

Early-class, weekday, and instructor categories have equal weight. Unconfigured categories are excluded. If no preferences are configured, every feasible plan scores 50; the search returns up to three plans in deterministic traversal order.

All ratings use a single 0–5 scale with 0.5 steps, where 0 = Strongly Avoid, 2.5 = Neutral, and 5 = Strongly Prefer. 2.5 is the neutral midpoint: the sliders default to it, and it contributes nothing to the score. Ratings outside 0–5, including NaN, are rejected. The app still uses this 0–5 scale rather than a 1–5 scale, so no other part of the scoring model changes.

For early classes or a rated weekday, let `r` be a preference rating from 0 to 5. Let `N` be the plan's actual number of matching meetings over the semester. Let `M` be the sum, over required components, of the maximum matching-meeting count among each component's candidate sections after hard filtering. `M` is fixed for a request and does not depend on the selected plan. Set `q = N/M`, or `q = 0` if `M = 0`.

```text
Item score = 20 * (5 - r) + 20 * (2r - 5) * q
```

A rating of 0 favors fewer occurrences; 5 favors more. At the neutral rating `r = 2.5` the second term vanishes and the item contributes a flat 50 whatever the occurrence count, so an untouched slider expresses no preference. The weekday category averages the rated weekdays. Use a whole-day block to require a completely free day. Because conflicts can prevent simultaneous attainment of all component maxima, 100 points may be unattainable. Scores from different requests are not directly comparable.

Instructor scoring includes only components with at least one rated candidate instructor. For a section listing several instructors, the ratings of the rated ones are averaged; an unrated instructor is treated as the neutral 2.5 and is never divided by the instructor count. If a section lists no rated instructor at all, it keeps the neutral 2.5. Included component scores are averaged and multiplied by 20. Instructor preferences are entered per course and mapped to its components. Category weights are not configurable.

A course meeting twice per week counts twice per teaching week. Actual meeting dates determine semester counts. Multiple rooms for the same section, weekday, time, and date interval are merged into a single meeting; all rooms are displayed.

## Correctness and limitations

- A completed search certifies the top-k scores only under the supplied candidates, constraints, and objective. Any k tied plans may be returned; tied plans are not ordered beyond deterministic traversal, and the app shows how they differ instead of implying a ranking.
- A timeout with solutions returns the best plans found so far, without an optimality guarantee.
- A timeout without solutions does not establish infeasibility. The “No feasible timetable” message covers a missing required component, sections that conflict with each other, and hard constraints such as blocked weekdays, blocked periods, or the early-class prohibition. A search that fails only because every allowed combination overlaps reports the candidates it tried.
- Missing required components prevent automatic planning. The Python API has an explicit `allow_missing_components` override; the UI does not silently waive missing data.
- Each run reads the database again. Replacement data must preserve the expected schema and the CHI1000 component correction. The app, optimizer, CLI, and query helper use `data/term1_2026_2027.sqlite`. The former freshman-only file is retained for reference. Sections with incomplete meeting dates or times are excluded with warnings, while their component requirements remain in place.
- The data does not provide Lecture/Tutorial bindings or personal prerequisite records. These rules cannot be verified. A generated plan does not enroll the user in SIS.
- Adjacent meetings with the same end/start time do not conflict. There is no travel buffer or separate holiday, rescheduling, or exceptional teaching-week data; weekday and date intervals determine meetings.
- Multiple rooms are displayed together with a warning; the app does not guess the correct room.
- Historical versions are under `archive/v1.0.0/` and `archive/v2.0.0/`. The current application runs independently from the project root.

## Validation history

The original development notes report 14 core tests, including 25 randomized preference comparisons against exhaustive top-three scoring, early-class and weekday preference reversal, instructor ratings, hard constraints, dates, timeout distinctions, room deduplication, and the real dataset. Original UI checks covered automatic planning, manual editing, invalidation after input changes, infeasibility, and credit errors.

The originally reported environment was Python 3.13, Streamlit 1.66.1, and Pandas 3.1.0. Dependency lower bounds were not tested individually. These are historical claims, not a statement that those versions are installed in the current validation environment. See [reorganization notes](reorganization.md) for current checks.

## Changes from v2.0.0 to v2.0.1

Automatic and manual section selection share one timetable, validation report, and export area. Manual section choices show instructor names and meeting times. Details, scoring explanations, and data limitations are collapsed initially. Teaching weeks are limited to the selected sections' date range.

The version retains the v2.0.0 search objective and independent checker. The default data source now uses the full course snapshot; the adapter preserves the CHI1000 correction and handles unknown meeting times conservatively. Original regression checks additionally covered recommendation switching, persistent manual validation, missing components, stale results, blocked periods, infeasibility, and credit constraints. Original visual browser acceptance was not performed because the development environment could not bind a local server port.

## v2.0.2 usability fixes

These changes correct presentation and default-value problems without altering the architecture, the SQLite data, the branch-and-bound search, or the independent checker.

| Problem | Cause | Change |
| --- | --- | --- |
| Weekday sliders defaulted to 0 and instructor sliders to 5 | Hardcoded slider defaults on a 0–5 scale | Both default to the neutral 2.5, with a 0.5 step and visible 0 / 2.5 / 5 labels |
| “Class-free days” could count the weekend as free | `range(1, 8)` covered Monday–Sunday | `range(1, 6)` and the label “Class-free weekdays (Mon–Fri)” |
| A changed search time kept the old result on screen | The timeout was not part of the result signature | The timeout is hashed into the signature, and the stale-result notice names it |
| Tied plans looked identical | Only the score was shown | A comparison table lists each plan's sections and the times of the courses they disagree on |
| The infeasible notice blamed only blocked times | A single fixed sentence | The notice names missing components, conflicts, and hard constraints; the optimizer also reports the candidate counts it exhausted |

Float support: `model.validate_request` accepts integer or float ratings in `[0, 5]` and rejects NaN and infinite values, which the 0.5-step sliders can now produce. `optimizer.scoring` already used floating-point arithmetic, so the 0–5 objective is unchanged. The instructor fallback was corrected so that an unrated instructor is scored as the neutral 2.5 exactly once; previously the fallback value 2.5 was summed over all instructors and then divided by the instructor count, which lowered a section with two or more instructors toward 2.5 whether or not one of them was rated.
