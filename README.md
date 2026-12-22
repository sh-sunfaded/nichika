# Nichika

English | [日本語](README.ja.md)

A closure measuring instrument for trained neural networks. It injects a tiny rotational perturbation into the input and measures whether its effect (error transport) rides on the structure of the group.

## What is measured

The subject is a callable that maps an length-8 input (a tuple of quaternions) to a length-4 unit quaternion. There are two standard tasks.

- Synthetic regression (Task 1): input (q1, q2), correct answer is q1・q2
- Action regression (Task 2): input (q, v), correct answer is q・v・q^-1 (conjugation action)

The instrument measures the transported amount against input-side perturbation γ

```
delta^gamma(x) = f(gamma・x) ⊗ f(x)^-1
```

and judges with the following 4 quantities.

| Quantity | Meaning |
| --- | --- |
| Non-triviality | Radius of central transport (ratio measure; collapse-to-identity detection) |
| Consistency | x-independence of transport (median of intra-group relative variance) |
| Homomorphism | Relative distance between T(gh) and T(g)・T(h) |
| Cross nullness | Ratio of distances to the centers of other perturbations (report only) |

Judgment is in 4 classes (A: closure, B: non-closure recoverable within capacity, C: structural non-closure, D: contracting type). classify returns A/C/D, and the B/C separation is handled by the capacity curve (hill climbing with a fixed linear gauge). Thresholds are frozen by empirical calibration against 3 controls, and the acceptance condition for judgment is holding over the entire sweep interval. See FREEZE.md for the contents of the freeze.

In addition to the 4 quantities (point measurement), distribution measurements (energy distance between the transport distribution of synthetic perturbations and the group-composition distribution of individual transports) and hierarchical bootstrap intervals for consistency and homomorphism are reported in parallel.

## Installation

Python 3.10 or later. No dependencies.

```console
$ pip install git+https://github.com/sh-sunfaded/nichika
```

## Usage

Demo with 4 subjects (positive, negative, negative control, and trained MLP):

```console
$ nichika demo            # tabular (both tasks)
$ nichika demo --json     # JSON for machine reading
```

M1-c main measurement (one condition = JSON per task × training steps):

```console
$ nichika m1c --task product --steps 1200
$ nichika m1c --task action --steps 6000
```

M1-d drift curve (bulk measurement of checkpoints of one continuous training run):

```console
$ nichika m1d --task product
```

M1-e capacity curve (B/C separation. Paired measurement of identity stage and fixed linear gauge stage):

```console
$ nichika m1e --task product
```

M1-f high-stage capacity curve (capacity ladder 5 points 16/20/24/48/96. Real affine stage and single-hidden quaternion layer optimized with identity-decay annealing):

```console
$ nichika m1f --task product
```

M1-g asymptotic capacity curve (capacity ladder 9 points 16/20/24/48/96/192/384/96x2/192x2. Measures the 4-point grid = current / depth x2 / width x2 / both x2, up to the asymptotic stages of width-extension 2 stages and 2-hidden 2 stages):

```console
$ nichika m1g --point current --task product
```

The M1-g main measurement is heavy (tens of minutes per grid point × task), so run it split into components (grid point × task) and assemble when they finish. Components are fully deterministic with frozen random sequences, so there is no order dependence, and they can run in parallel with `--jobs`.

```console
$ python3 scripts/drive_m1g.py status
$ python3 scripts/drive_m1g.py run --all --jobs 8   # run incomplete components with 8 parallel
$ python3 scripts/drive_m1g.py assemble             # assemble m1g-results/m1g-report.json
```

Existing components are skipped (rerun with `--force`), so you can resume from the break even after interruption. If a component fails, other components do not stop, and a status table is reported at the end. `--smoke` checks the plumbing with a reduced protocol (cannot be used for assembly). Preliminary measurements (detection power and identity-decay constraint) run one point at a time with `scripts/m1g_preflight.py <rung> [iters] [lambda]`.

Score evaluation cuts off the remaining sweep angles as soon as there is a prospect that the provisional value will fall below the current best (early rejection). Cutoff does not change the acceptance judgment or the ratio-measure guard, so results completely match computing all sweep angles (calls that do not pass the best value always return full evaluation).

(nichika-scorer) is a prerequisite dependency. Distribution is the sdist on (PyPI) (C++ extension), and requires (g++) and (CPython) development headers. Installs with (pip install .). The guarantee of running on pure standard library only has been revoked. Delegating the annealing score evaluation to (C++) happens only when (--scorer) is attached; otherwise it is the (python) canonical path (kept as the canonical path for cross-checking). Since the order of operations does not change, it is (bit)-identical to the (python) canonical, and the component JSON records the used path ((scoring_path): (python) or (scorer)). (Bit)-identity is a per-machine property, so please run the golden test on the machine you introduce it on.

```console
$ pip install nichika-scorer
$ python3 scripts/drive_m1g.py run --all --jobs 8 --scorer
```

As a library:

```python
from nichika import MLPSubject, classify, measure

subject = MLPSubject([8, 24, 24, 4], seed=42)
subject.train(steps=1200, batch=16, lr=0.05, seed=43)

profile = measure(subject, thetas=(0.05, 0.1, 0.2, 0.4), seed=44)
print(classify(profile))
```

To measure the second task (action regression), fix the rotation q and switch the measurement mode:

```python
from nichika import MLPSubject, measure, rotation_q
from nichika import TASK2_ANGLES_RAD, TASK2_AXIS

q = rotation_q(TASK2_ANGLES_RAD[1], TASK2_AXIS)
subject = MLPSubject([8, 24, 24, 4], seed=42)
subject.train(steps=1200, batch=16, lr=0.05, seed=43, task="action")

profile = measure(subject, seed=44, mode="action", q=q)
```

To measure your own network, just pass a callable that accepts a length-8 input and returns a length-4 unit quaternion to `measure()`.

## Development

```console
$ python -m unittest discover -s tests -v
```

## License

Apache License 2.0
