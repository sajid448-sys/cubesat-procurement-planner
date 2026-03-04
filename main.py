#!/usr/bin/env python3
"""
Run the CubeSat procurement planner demo.
Usage: from project root, run:  python main.py [assembly_start_day]
Default assembly_start_day = 90 (days from today).
"""

import sys
from pathlib import Path

# Ensure project root is on path when running main.py
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from data.bom import get_toy_bom, BillOfMaterials
from planner.solver import solve_procurement


def main() -> None:
    assembly_start_day = int(sys.argv[1]) if len(sys.argv) > 1 else 90

    bom = get_toy_bom()
    # Optionally save toy BOM to data/bom_toy.json for inspection
    bom.save_json(ROOT / "data" / "bom_toy.json")

    plan = solve_procurement(bom, assembly_start_day=assembly_start_day)
    print(plan.summary())


if __name__ == "__main__":
    main()
