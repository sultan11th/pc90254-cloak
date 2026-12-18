# PC-90254 (acoustic-bandgap-cloak-v1): all three tiers below the published records

Physics Commons problem PC-90254, "acoustic-bandgap-cloak-v1: Constructive Broadband Acoustic Cloaking via Finite
Rigid-Cylinder Clusters" (https://openrsi.foundation/openrsi-physics/#commons/p/PC-90254, proposal issue
https://github.com/OpenRSI-Foundation/physics-commons/issues/1281). Benchmark repository:
https://github.com/radiatus-generis/acoustic-bandgap-cloak at commit 1181cde9c8e2cfe36638a41f5dbacfb5eb265e95.

Best found in a search. No claim of optimality.

## Result

`submission/submission.json` (5967 bytes, sha256 b1b477d6ae29a84718049cd6b6d5240e1481c2e8dfdaa17e946ef60b5efbe917), in
the schema of the benchmark's `challenger_submission.json`. Our eta is rounded up to 10 digits.

| Tier | Instance | Our eta | Record | Margin below record | eta_16 | eta(pi/2) | M+2 change |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| L1 | `easy_n16_mono_k16` | 0.7429233194 | 0.7430240928 | 1.008e-4 (0.014 %) | 0.9892681289 | 0.7429233193 | 2.44e-6 |
| L2 | `medium_n28_wideangle_k18` | 0.6645400172 | 0.8657842509 | 2.012e-1 (23.2 %) | 0.6645080942 | 0.7112704565 | 6.41e-7 |
| L3 | `hard_n36_broadband_k18_22` | 0.8410824666 | 0.8551956069 | 1.411e-2 (1.65 %) | 0.8411287659 | 0.7691802041 | 4.94e-6 |

Every rule of the benchmark passes in our checker, with these margins:

- radii inside [R_in, R_out] and pair distances at least d_min, each by at least 1.4e-10 (tol_geom is 1e-12)
- D4 mirror error exactly 0 (each layout is built from exact mirror images)
- |eta(M+2) - eta(M)| / eta(M+2) at most 4.94e-6 (limit 1e-5). From M+2 to M+4 the change is at most 2.7e-6.
- eta_16 and eta(pi/2) below 1 and below the concentric baseline on every tier

## Verification (`check_output.txt`)

We did not run the benchmark's own `src/check.py` (we do not run downloaded code). We read it and wrote our own.

- `src/eta.py`: our own implementation of the stated Foldy-Lax multipole formulas (Graf addition theorem, sound-hard
  T-matrix, symmetric diagonal scaling, trapezoid far-field quadrature with the stated number of nodes). It shares no
  code with the benchmark repository. It reproduces the three published records to about 4e-11 and their eta_16 values.
- `src/verify.py`: applies every rule of the benchmark (shape, radii, pair distances, D4 mirrors, eta at M, M+2 and
  M+4, the M+2 convergence test, the reported-eta test, strict improvement on the record, eta_16 and eta(pi/2)) and
  prints the margins. Run on the published challenger records it passes L1 and L2, and L3 "fails" only by 3.6e-11
  because the published L3 record is rounded down from 0.855195606936.
- `src/recheck.py`: a second check with the screening-stage `eta.py`, all 8 D4 group elements, and a comparison with
  the numbers in verify.py's output (agreement to 7e-13 relative or better).
- verify.py gives the same output on two machines (Python 3.13.18 with numpy 2.5.3 and scipy 1.18.1, and Python 3.12.9
  with numpy 2.3.4 and scipy 1.16.3), apart from reported-eta differences of order 1e-16.

To rerun (Python 3 with numpy and scipy):

```
curl -sLO https://raw.githubusercontent.com/radiatus-generis/acoustic-bandgap-cloak/1181cde9c8e2cfe36638a41f5dbacfb5eb265e95/instances.json
OMP_NUM_THREADS=1 python3 -I src/verify.py instances.json submission/submission.json > verify.txt
OMP_NUM_THREADS=1 python3 -I src/recheck.py src instances.json submission/submission.json verify.txt
```

## Layouts

Orbit spec (n8, nax, ndg) counts D4 orbits: n8 interior orbits of 8 points, nax axis orbits of 4, ndg diagonal
orbits of 4. Orbit parameters are in `results/chosen_params.json` (u = radii of the interior orbits, their angles in
(0, pi/4), then the axis radii and the diagonal radii).

- **L1, spec (1,1,1).** One orbit of 8 at radius 1.7215, 4 cylinders on the axes at 1.4669 and 4 on the diagonals at
  1.6938. A search over all 9 specs with 12 random starts each found this same layout as the best. It is close to the
  published record layout (same spec), 1.0e-4 lower.
- **L2, spec (3,0,1).** A tight ring of all 28 cylinders at radii 1.3637 to 1.3678, just outside R_in = 1.35, with
  neighbours almost touching (pair distance close to d_min = 0.30). Even a uniform ring of 28 at r = 1.35 gives
  eta = 0.672. A ring layout with spec (3,1,0) reaches 0.6618381667 but its M+2 change is 9.3e-6, close to the 1e-5
  limit, so we submit the (3,0,1) layout, whose M+2 change is 6.4e-7.
- **L3, spec (4,0,1).** A tight ring of 28 cylinders at radii 1.3500 to 1.3532 on the inner boundary, plus one orbit
  of 8 cylinders on the outer boundary R_out = 3.1 at an angle of 0.145 rad from the axes.

## How it was found

- `src/probe.py`: multi-start SLSQP over the D4 orbit parameters of every orbit spec with 8 n8 + 4 nax + 4 ndg = N,
  finite-difference gradients, pair-distance constraints, feasible random starts by rejection sampling, up to 4
  SLSQP rounds per start. Uniform random radii found L1 and L2. For L3 they reached only about 1.03, so starting radii
  were drawn close to R_in (R_in plus an exponential variable of scale 0.15), which found the L3 ring (4 starts per
  spec, 120 starts in all).
- `src/opt.py` with `src/eta_fast.py` (a vectorised copy of eta.py, equal to 13 digits): polish with every constraint
  held at a margin, an L1 search over all specs (108 starts), and `repair`, which moved the final layouts by at most
  1.1e-9 so that every constraint holds with a margin of at least 1e-10.
- `src/make_submission.py` writes the submission from `results/chosen_params.json` with eta from `src/eta.py`.
- `runs/` holds every search result (each line: spec, seed, eta, feasible, u, seconds). `results/candidates_screen.json`
  has the best three layouts per tier from the screening stage.

## Hardware and time

- Screening (all three tiers found below the records): one machine with a 192-core AMD EPYC 9684X, Python 3.12.9,
  numpy 2.3.4, scipy 1.16.3, about 40 minutes on 2026-12-18 from 01:32 UTC. Up to 32 worker processes.
- Checker, strict feasibility, L1 search and the submission file: a cloud workspace with 2 x86_64 cores, Python
  3.13.18, numpy 2.5.3, scipy 1.18.1, about 16 minutes on 2026-12-18 from 02:11 UTC.

## Files

- `submission/submission.json`: the three layouts.
- `check_output.txt`: output of verify.py on both machines and of recheck.py.
- `src/`: all code used (search, polish, repair, submission, checkers).
- `results/`: orbit parameters of the submitted layouts and the screening candidates.
- `runs/`: raw search results (screening stage in `runs/`, final stage in `runs/mac2/`).
- `log.md`: work log with UTC times.
- `trajectory/`: the redacted AI session of the screening stage (see the note there).
