"""
Bill of Materials (BOM) and supplier data models for CubeSat procurement.
Structured for a toy BOM with subsystems, components, and 2-3 suppliers per component.
"""

from dataclasses import dataclass, field
from typing import List
import json
from pathlib import Path


@dataclass
class SupplierOption:
    """One supplier option for a component: cost, lead time (days), minimum order quantity."""
    supplier_id: str
    unit_cost: float
    lead_time_days: int
    moq: int  # minimum order quantity


@dataclass
class Component:
    """A component in the BOM: id, quantity needed, and 2-3 supplier options."""
    component_id: str
    subsystem: str
    quantity_needed: int
    suppliers: List[SupplierOption]


@dataclass
class BillOfMaterials:
    """Toy BOM: list of components grouped by subsystem."""
    components: List[Component] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "components": [
                {
                    "component_id": c.component_id,
                    "subsystem": c.subsystem,
                    "quantity_needed": c.quantity_needed,
                    "suppliers": [
                        {
                            "supplier_id": s.supplier_id,
                            "unit_cost": s.unit_cost,
                            "lead_time_days": s.lead_time_days,
                            "moq": s.moq,
                        }
                        for s in c.suppliers
                    ],
                }
                for c in self.components
            ]
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BillOfMaterials":
        components = []
        for c in d.get("components", []):
            components.append(
                Component(
                    component_id=c["component_id"],
                    subsystem=c["subsystem"],
                    quantity_needed=c["quantity_needed"],
                    suppliers=[
                        SupplierOption(
                            supplier_id=s["supplier_id"],
                            unit_cost=s["unit_cost"],
                            lead_time_days=s["lead_time_days"],
                            moq=s["moq"],
                        )
                        for s in c["suppliers"]
                    ],
                )
            )
        return cls(components=components)

    def save_json(self, path: str | Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w") as f:
            json.dump(self.to_dict(), f, indent=2)

    @classmethod
    def load_json(cls, path: str | Path) -> "BillOfMaterials":
        with open(path) as f:
            return cls.from_dict(json.load(f))


def get_toy_bom() -> BillOfMaterials:
    """
    Toy BOM: a few CubeSat subsystems with 2-3 suppliers per component.
    Quantities, costs, lead times, and MOQs are illustrative.
    """
    return BillOfMaterials(components=[
        # Power subsystem
        Component(
            component_id="EPS-001",
            subsystem="Power",
            quantity_needed=1,
            suppliers=[
                SupplierOption("SolarInc", 1200.0, 45, 1),
                SupplierOption("PowerSpace", 980.0, 60, 2),
                SupplierOption("CubePower", 1100.0, 30, 1),
            ],
        ),
        Component(
            component_id="BAT-001",
            subsystem="Power",
            quantity_needed=2,
            suppliers=[
                SupplierOption("SolarInc", 350.0, 40, 2),
                SupplierOption("PowerSpace", 320.0, 55, 4),
            ],
        ),
        # C&DH (Command & Data Handling)
        Component(
            component_id="OBC-001",
            subsystem="C&DH",
            quantity_needed=1,
            suppliers=[
                SupplierOption("SpaceComp", 2200.0, 90, 1),
                SupplierOption("RadHardSys", 2800.0, 70, 1),
                SupplierOption("NanoComp", 1950.0, 100, 1),
            ],
        ),
        Component(
            component_id="MEM-001",
            subsystem="C&DH",
            quantity_needed=2,
            suppliers=[
                SupplierOption("SpaceComp", 180.0, 35, 2),
                SupplierOption("NanoComp", 160.0, 50, 4),
            ],
        ),
        # Communications
        Component(
            component_id="TRX-UHF",
            subsystem="Comms",
            quantity_needed=1,
            suppliers=[
                SupplierOption("CommsLab", 1500.0, 75, 1),
                SupplierOption("NanoAvionics", 1650.0, 55, 1),
            ],
        ),
        # ADCS (Attitude Determination and Control)
        Component(
            component_id="RW-001",
            subsystem="ADCS",
            quantity_needed=4,
            suppliers=[
                SupplierOption("ADCS-Pro", 800.0, 65, 2),
                SupplierOption("NanoAvionics", 720.0, 80, 4),
            ],
        ),
        Component(
            component_id="MAG-001",
            subsystem="ADCS",
            quantity_needed=1,
            suppliers=[
                SupplierOption("ADCS-Pro", 450.0, 40, 1),
                SupplierOption("SensorsSpace", 420.0, 50, 2),
            ],
        ),
    ])
