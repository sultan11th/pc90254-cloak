# PC-90254 log

## 2026-12-18 01:55 UTC, screening and folder set up

- Picked in the problem-selection session (101289d2) as the next problem. Proposal issue 1281 was accepted as
  PC-90254 at 2026-12-17 23:11 UTC. No solution issue existed at 01:42 UTC on 2026-12-18.
- Fetched the repository files at commit 1181cde (README, instances, submissions, log, src, scripts) through the
  GitHub API into ref/repo_1181cde. Read only, nothing from it was run.
- src/eta.py (own code from the README formulas) reproduces the three records to 10 digits and their eta_16 values.
- src/probe.py multi-start SLSQP over D4 orbit specs:
  - L1: 0.7429233192 (record 0.7430240928), spec (1,1,1). Min pair 2e-12 below d_min, needs a fix.
  - L2: 0.6618381662 (spec (3,1,0)) and 0.6645400169 (spec (3,0,1)), record 0.8657842509. Tight ring of 28 near
    R_in. A uniform ring of 28 at r = 1.35 gives 0.672.
  - L3: best about 1.03 from random starts (record 0.8551956069). Uniform ring of 36: best 1.12.
- The proposer's records came from 6 to 8 random starts per tier (challenger.log).

## 2026-12-18 01:58 UTC, L3 below its record

- Probe with starting radii biased toward R_in (exponential, scale 0.15), 4 starts per spec, 120 jobs:
  L3 0.8410824662 with spec (4,0,1) (record 0.8551956069). eta_16 0.841129, eta(pi/2) 0.769180, M+2 change 4.9e-6.
- All three tiers are now below their records in our float code. Best three per tier saved in
  results/candidates_screen.json. Next: own checker, strict feasibility margins, submission file.
- Folder packed for the user's MacBook Air M1 (the workstation is out of reach). CLAUDE.md compute section updated.

## 2026-12-18 02:11 UTC, MacBook session started

- This session is a claude.ai chat (Claude Opus 5.5) linked to the MacBook, not Claude Code running in the folder.
  The folder pc90254 on the MacBook Desktop was connected to the chat. Files were copied into the chat's cloud
  workspace for computing and written back to the MacBook folder at the end.
- Compute: the cloud workspace (x86_64, 2 cores, Python 3.13.18, numpy 2.5.3, scipy 1.18.1). The MacBook's own
  Linux workspace was still being set up when the work started.

## 2026-12-18 02:14 UTC, own checker

- Re-read the README, instances.json and src/check.py in ref/repo_1181cde (read only, nothing run).
- Wrote src/verify.py. It applies every rule in CLAUDE.md: radii and pair distance within tol_geom, D4 mirror error
  for the four mirror lines, eta at M, M+2 and M+4, the M+2 convergence test, the reported eta test, eta below the
  record, eta_16 and eta(pi/2) below min(1, concentric baseline). It uses src/eta.py.
- Run on the published challenger_submission.json: all three records reproduced to about 4e-11 absolute. L1 and L2
  pass every rule. L3 "fails" the record test by 3.6e-11 only because the record 0.8551956069 is the published
  value rounded down from 0.855195606936. This confirms the checker and the records agree.

## 2026-12-18 02:18 UTC, strict feasibility and L1 search

- Wrote src/eta_fast.py (vectorised copy of eta.py, agrees to 0 in the 13th digit on all three tiers) and
  src/opt.py (SLSQP over D4 orbit parameters, constraints held with margin 4e-10 inside the optimiser, a layout
  kept only if every constraint holds with margin 1e-10).
- Polished from results/candidates_screen.json:
  - L1 spec (1,1,1): 0.7429233193 (record 0.7430240928), now strictly feasible.
  - L2 spec (3,1,0): 0.6618381667. L2 spec (3,0,1): 0.6645400171. Both strictly feasible.
- L1 search, 12 random starts for each of the 9 orbit specs (108 starts, 218 s): the best is the same (1,1,1) layout at 0.7429233197.
  No spec gave a lower value. Best per spec: (1,0,2) 0.8709, (1,2,0) 0.9097, the rest above 1.06 (check the full list in runs/mac2/L1_search.jsonl).

## 2026-12-18 02:24 UTC, L3 strict feasibility

- The L3 layout from the screening touched R_in and R_out exactly and had a pair 1.1e-14 above d_min. An SLSQP
  polish from it with the margins (322 s) ended outside the margins and was not kept. Replaced the projection in
  src/opt.py (`repair`) by minimum-norm Gauss-Newton steps on the violated pair constraints with radii clipped to
  the margined bounds.
- Repair moves: L3 at most 1.1e-9 (eta 0.841082466233 to 0.841082466502), L2 (3,0,1) 9.6e-10, L1 3.2e-10.
  All six screened layouts are strictly feasible after repair.

## 2026-12-18 02:26 UTC, submission and check

- Chosen layouts in results/chosen_params.json: L1 (1,1,1) polished, L2 (3,0,1) polished (the (3,1,0) ring is 0.41 %
  lower but its M+2 change 9.3e-6 is close to the limit), L3 (4,0,1) repaired.
- src/make_submission.py wrote results/submission.json (eta from src/eta.py, metrics as in the example file,
  credit line from CLAUDE.md).
- src/verify.py on it: OVERALL PASS. L1 0.742923319338 (margin 1.008e-4), L2 0.664540017139 (margin 2.012e-1),
  L3 0.841082466502 (margin 1.411e-2). Largest M+2 change 4.94e-6. Output in results/verify_output.txt.
- Wrote results/README.md and results/summary_for_issue.md. Lines marked [arrhenius] in the summary need the
  screening session's model, effort, Claude Code version and hardware.
- trace/: this stage ran in a claude.ai chat, so there is no ~/.claude/projects record on the Mac. See
  trace/README.md.

## 2026-12-18 02:27 UTC, return package

- Files written back to the MacBook folder and packed as pc90254_return.tar.gz inside the folder (the Desktop
  itself was not connected to the chat).

## 2026-12-18 02:35 UTC, return package checked on the screening machine

- Return package from the final stage unpacked into a new folder and read (log, README, checker output, submission,
  all of src/). eta.py and probe.py are unchanged from the screening stage.
- No PC-90254 solution issue by anyone else. Issue 1281 unchanged since 2026-12-17 23:11 UTC. Benchmark repository
  still at 1181cde.
- Independent recheck (src/recheck.py, screening-stage eta.py, all 8 D4 group elements): every rule passes on all three
  tiers, and eta(M), eta(M+2) agree with the final stage's verify output to 7e-13 relative or better.
- src/verify.py rerun here (Python 3.12.9, numpy 2.3.4, scipy 1.16.3): same output apart from reported-eta
  differences of order 1e-16.
- Screening part of the session redacted into trajectory/screening_session.md (01:32 to 02:10 UTC). The final stage
  ran in a claude.ai chat and has no Claude Code session file (trace/mac_stage_note.md).
- Release folder prepared in release/ (README, submission, check output, code, runs, log, trajectory).
