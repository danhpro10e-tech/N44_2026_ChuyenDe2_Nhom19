"""Usage: python benchmark_minimax.py PATH_TO_PROJECT [--refined refined.json]."""
import argparse
import csv
import json
import math
import statistics
import sys
import timeit
from decimal import Decimal
from pathlib import Path

import numpy as np
import scipy
from scipy.optimize import minimize

BUDGETS = (13.91, 14, 14.2, 14.5, 15, 15.5, 15.65, 16, 18, 20)
OUTPUT = Path(__file__).resolve().parent


def active_set(weights, floors, total):
    """Solve sum(max(floor_i, alpha * weight_i)) = total by a sorted sweep."""
    breaks = sorted((floor / w, w) for w, floor in zip(weights, floors))
    residual = total - math.fsum(floors)
    if residual < 0:
        raise ValueError("Budget below the sum of floors")
    level, slope = breaks[0]
    passes = 1
    for next_level, weight in breaks[1:]:
        cost = (next_level - level) * slope
        if residual <= cost:
            break
        residual -= cost
        level = next_level
        slope += weight
        passes += 1
    alpha = level + residual / slope
    return [max(floor, alpha*w) for w, floor in zip(weights, floors)], passes


def bisection(weights, floors, total):
    if math.fsum(floors) > total:
        raise ValueError("Budget below the sum of floors")
    lo, hi = 0.0, total / min(weights)
    for _ in range(55):
        mid = (lo + hi) / 2
        if sum(max(floor, mid*w) for w, floor in zip(weights, floors)) > total:
            hi = mid
        else:
            lo = mid
    return [max(floor, lo*w) for w, floor in zip(weights, floors)], 55


def slsqp_solver(weights, floors, total):
    floor = np.asarray(floors)
    coeff = np.asarray(weights)**3
    n = coeff.size
    x0 = floor + (total - sum(floors)) / n
    x0 = np.r_[x0, max(coeff / x0**3)]
    equality_grad = np.r_[np.ones(n), 0.]
    objective_grad = np.r_[np.zeros(n), 1.]
    constraints = [
        {"type": "eq", "fun": lambda x: x[:-1].sum() - total,
         "jac": lambda _: equality_grad},
        {"type": "ineq", "fun": lambda x: x[-1] - coeff/x[:-1]**3,
         "jac": lambda x: np.c_[np.diag(3*coeff/x[:-1]**4), np.ones(n)]},
    ]
    res = minimize(lambda x: x[-1], x0, method="SLSQP",
                   jac=lambda _: objective_grad,
                   bounds=[(f, None) for f in floor]+[(0., None)],
                   constraints=constraints, options={"ftol": 1e-12, "maxiter": 200})
    if not res.success:
        raise RuntimeError(res.message)
    return list(res.x[:-1]), int(res.nit)


def objective(coeffs, durations):
    return max(c / h**3 for c, h in zip(coeffs, durations))


def certify_case(total, coeff_lo, coeff_hi, duration_lo, duration_hi):
    from certify import iv, rounded_durations, upper
    from low_torque import epigraph_interval
    from check_samples import sample

    lower_times, _ = active_set([math.cbrt(c) for c in coeff_lo], duration_lo, total)
    lower_jerk = objective(coeff_lo, lower_times) - 1e-10
    assert epigraph_interval(coeff_lo, duration_lo, lower_jerk).a > iv.mpf(str(total)).b
    weights = [math.cbrt(c) for c in coeff_hi]
    # Reserve time for rounding to integer microseconds before checking safety.
    safe = [h + 0.00001 for h in duration_hi]
    if math.fsum(safe) > total:
        return {"T_s": total, "status": "infeasible_for_safe_floors"}
    times, _ = active_set(weights, safe, total)
    durations, ticks = rounded_durations(times, total)
    assert Decimal(sum(ticks)) == Decimal(str(total)) * 10**6
    assert all(h.a >= iv.mpf(f).b for h, f in zip(durations, duration_hi))
    z_upper = max(upper(iv.mpf(c) / h**3) for c, h in zip(coeff_hi, durations))
    rounded = [tick / 1e6 for tick in ticks]
    series = [sample(i, h, 2001) for i, h in enumerate(rounded)]
    sampled_tau = np.max([s["tau"].max(axis=(0, 1)) for s in series], axis=0)
    sampled_jerk = max(abs(s["jerk"]).max() for s in series)
    assert all(sampled_tau <= [.65, .35])
    assert sampled_jerk <= z_upper
    return {"T_s": total, "z_lower": lower_jerk, "z_upper": z_upper,
            "gap": z_upper - lower_jerk,
            "allocation_s": rounded, "grid_jerk": float(sampled_jerk),
            "grid_tau_1": float(sampled_tau[0]), "grid_tau_2": float(sampled_tau[1]),
            "active_segments": [i+1 for i, (h, f) in enumerate(zip(times, safe))
                                if abs(h-f) < 1e-10]}


def benchmark(data, floor_data):
    high = data["Chi"]
    weights = [math.cbrt(c) for c in high]
    floors = [h + 0.00001 for h in floor_data["duration_upper"]]
    rows = []
    measured = ((active_set, 5000), (bisection, 1500), (slsqp_solver, 120))
    for total in BUDGETS:
        reference = objective(high, active_set(weights, floors, total)[0])
        for method, repeats in measured:
            def run():
                return method(weights, floors, total)
            durations, iterations = run()
            peak = objective(high, durations)
            error = abs(peak-reference)
            assert abs(math.fsum(durations)-total) < 1e-10
            assert all(h >= f-1e-12 for h, f in zip(durations, floors))
            assert error < 1e-9, (method.__name__, total, error)
            times = [1e6*t/repeats for t in timeit.repeat(run, repeat=9, number=repeats)]
            rows.append({"T_s": total, "method": method.__name__,
                         "median_us": statistics.median(times),
                         "min_us": min(times), "max_us": max(times),
                         "iterations": iterations, "jerk_surrogate": peak,
                         "error_from_active_set": error})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--refined", type=Path)
    parser.add_argument("--refine", action="store_true", help="Recompute tighter interval bounds")
    args = parser.parse_args()
    root = args.project.resolve()
    sys.path[:0] = [str(root/"robot2d"), str(root/"report2r/evidence")]
    data = json.loads((root/"report2r/expanded/results.json").read_text())
    floors = json.loads((root/"robot2d/low_torque_result.json").read_text())
    if args.refine:
        import time
        from certify import jerk_bounds, make_path
        from low_torque import duration_bounds
        start = time.perf_counter()
        segments = [{"coeff": jerk_bounds(seg, 7, tolerance=.002),
                     "duration": duration_bounds(seg, tolerance=.0001)} for seg in make_path()]
        refined = {"seconds": time.perf_counter() - start, "segments": segments}
        (OUTPUT/"refined.json").write_text(json.dumps(refined, indent=2)+"\n")
    elif args.refined:
        refined = json.loads(args.refined.read_text())
    else:
        refined = None

    rows = benchmark(data, floors)
    with (OUTPUT/"So_sanh_thuat_toan_jerk_2R.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    common = [data["Clo"], data["Chi"], floors["duration_lower"], floors["duration_upper"]]
    verification = {"original": [certify_case(t, *common) for t in (14.2, 16.0)]}
    if refined:
        lo, hi, _ = zip(*(x["coeff"] for x in refined["segments"]))
        fl, fh, _ = zip(*(x["duration"] for x in refined["segments"]))
        verification["refined"] = [certify_case(t, lo, hi, fl, fh) for t in (14.2, 16.0)]
        verification["precompute_refined_s"] = refined["seconds"]
    verification["versions"] = {"python": sys.version.split()[0], "scipy": scipy.__version__,
                                "numpy": np.__version__}
    (OUTPUT/"Kiem_chung_nghiem_jerk_2R.json").write_text(json.dumps(verification, indent=2)+"\n")
    for row in rows:
        if row["T_s"] in (14.2, 16.0):
            print(row)
    print(json.dumps(verification, indent=2))


if __name__ == "__main__":
    main()
