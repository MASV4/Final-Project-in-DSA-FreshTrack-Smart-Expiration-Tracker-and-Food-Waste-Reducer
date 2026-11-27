"""Run:  python benchmarks/run_benchmarks.py   -> writes tables + graphs to benchmarks/results/"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from services import benchmark_charts, benchmark_service  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")


def main():
    os.makedirs(OUT, exist_ok=True)
    res = benchmark_service.run()
    json.dump(res, open(os.path.join(OUT, "results.json"), "w"), indent=2)
    for key in ("sort", "topk", "search"):
        rows = res[key]
        with open(os.path.join(OUT, f"{key}.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader(); w.writerows(rows)
        print(f"\n== {key} (ms) ==")
        print(*rows[0].keys(), sep="\t")
        for r in rows:
            print(*[f"{v:.4f}" if isinstance(v, float) else v for v in r.values()], sep="\t")
    for name in benchmark_charts.CHARTS:
        benchmark_charts.render(name, res, os.path.join(OUT, f"{name}.png"))
    print("\nverdict:", benchmark_service.verdict(res))
    print("saved to", OUT)


if __name__ == "__main__":
    main()
