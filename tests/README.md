# Tests

`{{PROJECT}}`'s permanent suite lives here; no test ships. Permanent tests live
outside `workspace/` and never import or depend on it. A worker writes permanent
tests here only when the active milestone names the path.

There is no shipped test runner and no shipped test file. The project maps its
runner's targeted, whole-suite, last-failure, and discovery terms in
`workspace/planner/STATE.md` section 7; a runner with no last-failure selector
records the failing target explicitly.
