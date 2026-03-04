"""
Procurement planner: computes a feasible procurement plan that meets a specified
assembly start date while minimizing total cost. Uses a small MILP (PuLP).
"""

from dataclasses import dataclass, field
from typing import List

from pulp import LpProblem, LpMinimize, LpVariable, LpBinary, lpSum, LpStatus, PULP_CBC_CMD

from data.bom import BillOfMaterials, Component, SupplierOption


@dataclass
class OrderLine:
    """One order line: component, chosen supplier, quantity, cost, lead time, latest order date."""
    component_id: str
    subsystem: str
    supplier_id: str
    quantity: int
    unit_cost: float
    total_cost: float
    lead_time_days: int
    latest_order_by_day: int  # days from today; order must be placed by this day


@dataclass
class ProcurementPlan:
    """Result: feasible plan with total cost and per-line orders."""
    assembly_start_day: int
    total_cost: float
    orders: List[OrderLine] = field(default_factory=list)
    status: str = ""

    def summary(self) -> str:
        lines = [
            f"Assembly start: day {self.assembly_start_day} (from today)",
            f"Total cost: {self.total_cost:.2f}",
            f"Solver status: {self.status}",
            "",
            "Orders:",
        ]
        for o in self.orders:
            lines.append(
                f"  {o.component_id} ({o.subsystem}): {o.supplier_id} "
                f"qty={o.quantity} cost={o.total_cost:.2f} lead={o.lead_time_days}d order_by_day={o.latest_order_by_day}"
            )
        return "\n".join(lines)


def solve_procurement(
    bom: BillOfMaterials,
    assembly_start_day: int,
    solver_name: str = "PULP_CBC_CMD",
) -> ProcurementPlan:
    """
    Solve the procurement problem: choose one supplier per component, quantity >= max(need, MOQ),
    such that lead_time_days <= assembly_start_day, minimizing total cost.

    Model:
    - x[c,s] = 1 if component c is sourced from supplier s (binary).
    - One supplier per component: sum_s x[c,s] = 1.
    - Feasibility: only allow supplier s for c if lead_time_days <= assembly_start_day.
    - Quantity for c from s: q[c,s] = quantity_needed if qty_needed >= MOQ else MOQ (we use max(need, MOQ) per (c,s)).
    - Cost = sum_c sum_s x[c,s] * (unit_cost[c,s] * qty[c,s]).
    """
    prob = LpProblem("CubeSat_Procurement", LpMinimize)

    comps = list(bom.components)

    # For each component c and each supplier index s for that component
    # x[c,s] = 1 if we choose supplier s for component c
    x = {}
    qty = {}
    for c in comps:
        for si, sup in enumerate(c.suppliers):
            if sup.lead_time_days <= assembly_start_day:
                key = (c.component_id, si)
                x[key] = LpVariable(f"x_{c.component_id}_{si}", cat=LpBinary)
                order_qty = max(c.quantity_needed, sup.moq)
                qty[key] = order_qty

    # Objective: minimize total cost
    prob += lpSum(
        x[(c.component_id, si)] * (c.suppliers[si].unit_cost * qty[(c.component_id, si)])
        for c in comps
        for si in range(len(c.suppliers))
        if (c.component_id, si) in x
    ), "TotalCost"

    # Constraint: exactly one supplier per component
    for c in comps:
        prob += (
            lpSum(x[(c.component_id, si)] for si in range(len(c.suppliers)) if (c.component_id, si) in x) == 1,
            f"OneSupplier_{c.component_id}",
        )

    solver = PULP_CBC_CMD(msg=0)
    prob.solve(solver)
    status = LpStatus[prob.status]

    orders: List[OrderLine] = []
    total_cost = 0.0
    for c in comps:
        for si in range(len(c.suppliers)):
            key = (c.component_id, si)
            if key not in x:
                continue
            if x[key].varValue and x[key].varValue > 0.5:
                sup = c.suppliers[si]
                order_quantity = qty[key]
                cost = sup.unit_cost * order_quantity
                total_cost += cost
                latest_order = assembly_start_day - sup.lead_time_days
                orders.append(
                    OrderLine(
                        component_id=c.component_id,
                        subsystem=c.subsystem,
                        supplier_id=sup.supplier_id,
                        quantity=order_quantity,
                        unit_cost=sup.unit_cost,
                        total_cost=cost,
                        lead_time_days=sup.lead_time_days,
                        latest_order_by_day=latest_order,
                    )
                )
                break

    return ProcurementPlan(
        assembly_start_day=assembly_start_day,
        total_cost=total_cost,
        orders=orders,
        status=status,
    )
