"""Command line of fslca: `fslca compute` and `fslca example`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from fslca.examples import NOTE, example_bom, example_factors
from fslca.model import Request
from fslca.reference import ReferenceKernel
from fslca.sdata_io import (
    bom_from_sdata,
    factors_from_sdata,
    read,
    result_to_sdata,
    write,
)


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="fslca",
        description="Screening estimate of the global warming potential from cradle to gate "
        "with parameter uncertainty (triangular numbers).",
    )
    sub = p.add_subparsers(dest="command", required=True)

    c = sub.add_parser("compute", help="combine a BOM with factors")
    c.add_argument("bom", type=Path, help="BOM as sdata JSON (material, mass_kg in kg)")
    c.add_argument(
        "--factors",
        type=Path,
        help="factors as sdata JSON (gwp_min/mode/max in kg CO2e/kg); "
        "without this option the example factors are used",
    )
    c.add_argument("-o", "--output", type=Path, required=True, help="result file (sdata JSON)")

    e = sub.add_parser("example", help="write an example object as an sdata file")
    e.add_argument("kind", choices=["bom", "factors"])
    e.add_argument("-o", "--output", type=Path, required=True, help="target file (sdata JSON)")
    return p


def _compute(args: argparse.Namespace) -> int:
    bom = read(args.bom)
    if args.factors is None:
        factors = example_factors()
    else:
        factors = read(args.factors)
    request = Request(bom_from_sdata(bom), factors_from_sdata(factors))
    result = ReferenceKernel().compute(request)
    if args.factors is None:
        print(f"Note: {NOTE}", file=sys.stderr)
    if result.unmatched:
        print(
            "Warning: no factor for " + ", ".join(result.unmatched),
            file=sys.stderr,
        )
    write(result_to_sdata(result, bom.sname, factors.sname), args.output)
    g = result.total
    print(
        f"Total global warming potential: {g.min:.2f} / {g.mode:.2f} / {g.max:.2f} kg CO2e "
        "(min / mode / max)"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "compute":
            return _compute(args)
        obj = example_bom() if args.kind == "bom" else example_factors()
        write(obj, args.output)
        return 0
    except (ValueError, json.JSONDecodeError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
