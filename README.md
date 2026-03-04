# CubeSat Procurement Planner

A small procurement planner that takes a toy bill of materials (BOM), a few subsystems, and 2–3 suppliers per component—each with different costs, lead times, and minimum order quantities—and computes a feasible procurement plan that meets a given assembly start date while minimizing total cost.

## Quick start

**Windows (easiest):** Double-click `run-planner.bat`. It will ask for the assembly start horizon in days (e.g. `90` or `30`). Type a number and press Enter—or just press Enter to use the default 90. The plan appears in the same window; it will pause at the end so you can read it before closing.

First time only: install dependencies from the project folder:

```bash
pip install -r requirements.txt
```

**From the command line** you can also run `python main.py 90` (or any number of days). Same result, just no prompt—handy if you’re scripting or prefer the terminal.

---

## Data modeling: formats and libraries

I wanted the BOM to be easy to read, easy to change, and easy to plug into an optimizer without pulling in heavy dependencies.

**Structures.** The BOM is modeled in Python with `dataclasses`: a `BillOfMaterials` is a list of `Component`s, and each `Component` has an id, subsystem, quantity needed, and a list of `SupplierOption`s. Each supplier option has `supplier_id`, `unit_cost`, `lead_time_days`, and `moq`. That’s enough for the planner and leaves room to add things like obsolescence risk or multi-period demand later without changing the core shape.

**Formats.** The toy BOM lives in code in `data/bom.py` (`get_toy_bom()`). For persistence and sharing I use **JSON**: the same structures serialize to a single file (e.g. `data/bom_toy.json`, written when you run `main.py`). Load/save are done via `BillOfMaterials.from_dict()` / `.to_dict()` and `.load_json()` / `.save_json()`, so you can edit the BOM in a text editor or generate it from another tool. Example snippet:

```json
{
  "components": [
    {
      "component_id": "EPS-001",
      "subsystem": "Power",
      "quantity_needed": 1,
      "suppliers": [
        { "supplier_id": "SolarInc", "unit_cost": 1200.0, "lead_time_days": 45, "moq": 1 },
        { "supplier_id": "PowerSpace", "unit_cost": 980.0, "lead_time_days": 60, "moq": 2 }
      ]
    }
  ]
}
```

**Libraries.** For data and I/O I only use the standard library: `dataclasses`, `json`, and `pathlib`. For optimization I use **PuLP** with the **CBC** solver: no commercial licenses, clear model syntax, and enough for this problem size.

---

## Why this solver (MILP with PuLP + CBC)

The problem is set up as a small **mixed-integer linear program (MILP)**. For each component we choose exactly one supplier (binary variables). The order quantity for that choice is `max(quantity_needed, MOQ)`. We only allow suppliers whose lead time is at most the assembly start horizon, and we minimize total cost (unit cost × order quantity over all chosen supplier–component pairs).

I chose MILP for a few reasons. The constraints—“one supplier per component” and “only use suppliers that can deliver in time”—and the linear cost fit naturally into a linear model. A greedy rule like “pick the cheapest feasible supplier per component” would be simpler to code but doesn’t necessarily give the best overall cost when MOQs and multiple components interact; the MILP gives a well-defined optimum for this single-period setup. I didn’t use constraint programming here because the objective and constraints are linear and MILP is the usual tool for that. PuLP keeps the formulation readable, and CBC is free and sufficient for this demo size—no need for Gurobi or CPLEX for a toy planner. The model stays small (one binary per feasible component–supplier pair), so it’s easy to extend later (e.g. multi-period or risk terms) without changing the overall approach.

---

## How I’d add uncertainty (lead times and supplier failure)

The current model is deterministic: fixed lead times and no supplier failures. Here’s how I’d extend it.

**Lead time uncertainty.** I’d treat lead time as random (e.g. a distribution per supplier). A simple first step is to use a **safety lead time**: take a high percentile (e.g. 95th) of that distribution and use it as the “effective” lead time in the same model, so we order earlier and the plan is more robust to delays. For something more principled, I’d add **chance constraints** (e.g. probability of on-time delivery above a threshold), approximated with scenarios or sample-average methods, or formulate a **two-stage stochastic program**: first stage = supplier selection (and possibly order timing), second stage = recourse (expediting, backup supplier) once lead times are realized, solved via scenario trees or SAA. A minimal change without touching the solver would be a configurable buffer (e.g. add X days to each supplier’s lead time) before comparing to the assembly date.

**Supplier failure or disruption.** I’d introduce the possibility that a supplier is unavailable (probability or explicit scenarios). Then **robust optimization** could enforce that the plan still works when up to K suppliers (or key components) fail—e.g. by requiring a second feasible source for critical items. Alternatively, a **stochastic program** over scenarios where some suppliers are down would minimize expected cost (or expected cost plus a penalty for shortfall). **Dual sourcing** (allowing two suppliers per component, e.g. primary + backup or split quantities) would reduce single-point failure and could be combined with constraints or objective terms that limit exposure to any one supplier. I’d also consider a **risk term** in the objective (e.g. variance of cost or probability of missing the assembly date) and tune the trade-off between expected cost and risk.

All of that would mean extending the BOM (e.g. lead time distributions, failure probabilities, or scenario definitions) and the PuLP model (extra variables/constraints for scenarios or robustness), but the same idea would hold: align build schedules with supplier capabilities and optimize cost (and risk) under uncertainty.

---

## Suggested reading

- NASA NEPP, “CubeSat Parts Lists and Supply Chain”, ETW 2015 presentation.
- NanoAvionics, “Navigating CubeSat and Small Satellite Procurement”.

---

## Repo layout

```
cubesat-procurement-planner/
├── README.md
├── requirements.txt
├── run-planner.bat      # Double-click: prompts for days, runs planner, shows result
├── main.py              # Entry point: load BOM, run planner, print plan
├── data/
│   ├── __init__.py
│   ├── bom.py           # BOM and supplier data models + toy BOM
│   └── bom_toy.json     # Generated toy BOM (after first run)
└── planner/
    ├── __init__.py
    └── solver.py        # MILP formulation and solve (PuLP + CBC)
```

