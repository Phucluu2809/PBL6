"""Separate Top-K identity verification experiment with per-search calibration."""

from scripts.benchmark_open_set_next import csv_records, pareto_points, run, setup, write_csv, write_json


def main():
    output, bench = setup()
    folds, _, totals = run(bench, counts=(1, 2, 3), multicandidate=True)
    write_json(output / "next_multicandidate.json",
               {"parameters": bench.parameters, "results": totals, "pareto": pareto_points(totals), "folds": folds})
    write_csv(output / "next_multicandidate.csv", csv_records(folds))
    print(f"P6: {len(folds)} separately calibrated fold/protocol results written to {output}")


if __name__ == "__main__":
    main()
