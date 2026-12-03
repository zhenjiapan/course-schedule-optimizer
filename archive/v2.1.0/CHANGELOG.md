# 2026-11-13: Term 2 section verification

- Verified all displayed sections and meeting times in SIS for CSC3001 (3), DDA2001 (11), CSC3200 (4), PHY1001 (16), GFN1000 (42), and CEC2000 (12). Added 88 Term 2 sections to a new database copy.
- Updated the spring course guide PDF and documented that the bundled database contains both terms. The app and CLI continue to default to Term 1; the query helper accepts an optional term filter.
- New totals: 494 courses, 1,564 sections, 1,605 meetings, 1,944 weekday associations. The original repository was not changed.

# Changelog

## H-prefix data refresh — November 9, 2026

- Checked all HKSL, HSS, and HST catalog codes in SIS. Added HSS1004, HSS1006, HSS1010, and HSS1011 with all eight target-term sections and meetings. HKSL had no target-term offering and HST entries were unscheduled.
- Default database now contains 493 courses, 1,476 sections, 1,517 meetings, and 1,846 weekday associations. Integrity and foreign-key checks passed.

## Data refresh — November 9, 2026

- Replaced the default 2026–27 Term 1 database with the completed A–G SIS snapshot: 489 courses, 1,468 sections, 1,509 meetings, and 1,834 weekday associations.
- Finished checking all F- and G-prefix subjects at every course level using the SIS course catalog and full section view. Courses without target-term sections were excluded.
- Preserved the schema, original course details, and the earlier 34-course reference database. SQLite integrity and foreign-key checks passed. Enrollment availability and Lecture/Tutorial bindings are not stored.

## v2.1.0

### Fixes

- Plan comparison shows all selected components for each course and resolves meeting times by course and section code.
- Clarified that neutral weekday ratings still count toward the weekday average. After an exhaustive infeasible search, the app suggests changing courses or relaxing hard constraints.


- Weekday and instructor sliders now default to the neutral rating 2.5 on a 0–5 scale with 0.5 steps. Previously weekdays defaulted to 0 (strongly avoid) and instructors to 5 (strongly prefer), so untouched sliders implied a preference.
- “Class-free days” is now “Class-free weekdays (Mon–Fri)” and counts weekdays 1–5 only; weekends are no longer counted as free.
- The maximum search time is part of the result signature, so changing it invalidates the previous plans and the stale-result notice says why.
- Recommended plans show a comparison table of the section each plan selects, plus the meeting times of the courses the plans disagree on. The objective and top-k search are unchanged.
- The infeasible notice now covers missing course components, section conflicts, and hard constraints, and the optimizer reports the candidates it exhausted.
- Multi-instructor sections now average the ratings of rated instructors. Sections with no rated instructors receive the neutral score of 2.5.
- Input validation rejects NaN and infinite ratings and accepts half-point values.

### Tests

- Core suite: 20 tests, including new cases for half-point ratings, float validation, the neutral instructor fallback, distinct tied plans, and the missing-component message.
- UI suite: identifier-based dataframe assertions, plus checks for the neutral slider defaults, the weekday metric label, the comparison tables, timeout invalidation, and the infeasible message.

## v2.0.1

### Features

- A shared weekly timetable, validation report, and export area for recommended and manually edited schedules.
- Section labels showing instructors and meeting times.
- Persistent manual selections and invalidation of recommendations when inputs change.

### Data compatibility

- The app, CLI, optimizer, and query helper use the full `term1_2026_2027.sqlite` snapshot containing 387 courses at the v2.0.1 checkpoint (now refreshed to 489 courses).
- The read-only adapter preserves the CHI1000 Lecture-only correction without editing the database.
- Expanded SIS component labels map to matching section codes.
- Sections with incomplete meeting dates or times are excluded with warnings; required components remain enforced.

### Repository

- Current source files at the root, with dedicated data, examples, tests, and documentation directories.
- Historical versions retained in `archive/v1.0.0/` and `archive/v2.0.0/`.
- English documentation and interface text; original Chinese course names and raw SIS data retained.
- A linked live demo, cloud deployment settings, and a core-test workflow for Python 3.10 and 3.13.
- macOS metadata removed and ignored.

### Validation and limitations

- The 16-test core suite passed locally on Python 3.12 before this update.
- Automated core checks run in GitHub Actions. Their results are available on the Actions page.
- Streamlit UI regression tests and browser visual acceptance were not rerun during this repository documentation update.
- The data is a static snapshot. Prerequisites and Lecture/Tutorial bindings absent from the source data cannot be verified. The application does not perform enrollment in SIS.

## v2.0.0

Historical preference-based optimizer with backtracking, branch-and-bound search, an independent checker, and a Streamlit interface.

## v1.0.0

Historical manual course-selection and hard-constraint validation application.
