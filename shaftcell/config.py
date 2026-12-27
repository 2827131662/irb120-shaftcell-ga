"""Transparent model data. Dimensions are in metres, angles in degrees unless noted."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict, List, Tuple


# ABB IRB 120-3/0.6 standard DH rows: (d_i, a_i, alpha_i, theta_offset_i).
# Geometry: ETH Zurich Robot Dynamics exercise 1a; limits and speeds: ABB 3HAC035960-010.
DH_ROWS: Tuple[Tuple[float, float, float, float], ...] = (
    (0.290, 0.000, -1.5707963267948966, 0.0),
    (0.000, 0.270, 0.0, -1.5707963267948966),
    (0.000, 0.070, -1.5707963267948966, 0.0),
    (0.302, 0.000, 1.5707963267948966, 0.0),
    (0.000, 0.000, -1.5707963267948966, 0.0),
    (0.072, 0.000, 0.0, 0.0),
)
JOINT_LIMITS_DEG: Tuple[Tuple[float, float], ...] = (
    (-165.0, 165.0),
    (-110.0, 110.0),
    (-110.0, 70.0),
    (-160.0, 160.0),
    (-120.0, 120.0),
    (-400.0, 400.0),
)
JOINT_VELOCITY_DEG_S: Tuple[float, ...] = (250.0, 250.0, 250.0, 320.0, 320.0, 420.0)
# No acceleration limit is given in the public product specification. This is a model
# assumption: constant acceleration equal to k * v_max during each ramp.
ACCEL_RATIO_1_PER_S: float = 1.6

OPS_PER_UNIT: int = 7
OP_CODES: Tuple[str, ...] = ("S2P", "A2P", "P2F", "G2F", "F2P", "B2P", "P2O")
OP_NAMES: Tuple[str, ...] = (
    "Raw shaft to press",
    "Bearing A to press",
    "Pressed shaft to buffer",
    "Gear to buffered shaft",
    "Geared shaft to press",
    "Bearing B to press",
    "Finished shaft to output",
)


@dataclass(frozen=True)
class OperationSpec:
    code: str
    name: str
    source: str
    target: str
    pick_dwell_s: float
    place_dwell_s: float


@dataclass(frozen=True)
class StationSpec:
    """A taught top-down service point and its raised approach configuration."""

    name: str
    label_cn: str
    contact_deg: Tuple[float, float, float, float, float, float]
    approach_deg: Tuple[float, float, float, float, float, float]
    tip_xyz_m: Tuple[float, float, float]
    color: str


# Candidate configurations were obtained offline from the DH model by sampling the
# joint ranges, then filtered for a downward tool axis and a 100-125 mm tip height.
# The chosen q_approach raises the tool tip to 230-236 mm while staying nearby.
STATIONS: Dict[str, StationSpec] = {
    "HOME": StationSpec("HOME", "原点", (0, 0, 0, 0, 0, 0), (0, 0, 0, 0, 0, 0), (0.459, 0.0, 0.630), "#64748b"),
    "OUT": StationSpec("OUT", "成品托盘", (-92, 29, 42, 53, 8, -44), (-93.5, 9.9, 41.2, 52.0, 12.0, -42.7), (0.006, -0.334, 0.112), "#2563eb"),
    "BB": StationSpec("BB", "轴承B料盘", (-88, 36, 34, -118, -41, 11), (-86.0, 20.9, 30.7, -118.7, -47.3, 15.9), (0.102, -0.319, 0.121), "#7c3aed"),
    "GEAR": StationSpec("GEAR", "齿轮料盘", (-50, 27, 44, -43, -3, -283), (-48.5, 10.5, 43.2, -42.1, -4.9, -281.9), (0.225, -0.260, 0.122), "#d97706"),
    "PRESS": StationSpec("PRESS", "压装机", (-15, 25, 47, -114, 7, -327), (-13.6, 8.9, 46.0, -112.1, 11.0, -328.9), (0.314, -0.102, 0.123), "#dc2626"),
    "FIXTURE": StationSpec("FIXTURE", "装配缓冲台", (23, 43, 20, -28, 50, 75), (23.8, 29.3, 13.7, -29.2, 61.1, 71.6), (0.330, 0.079, 0.112), "#0f766e"),
    "BA": StationSpec("BA", "轴承A料盘", (52, 25, 52, -14, -20, 191), (52.5, 5.6, 48.9, -15.7, -5.8, 189.0), (0.196, 0.271, 0.124), "#9333ea"),
    "RAW": StationSpec("RAW", "毛坯轴料盘", (84, 26, 49, -14, -13, -25), (84.6, 3.8, 50.6, -11.2, -5.3, -27.1), (0.027, 0.336, 0.120), "#16a34a"),
}

OPERATIONS: Tuple[OperationSpec, ...] = (
    OperationSpec("S2P", OP_NAMES[0], "RAW", "PRESS", 0.24, 0.34),
    OperationSpec("A2P", OP_NAMES[1], "BA", "PRESS", 0.20, 0.34),
    OperationSpec("P2F", OP_NAMES[2], "PRESS", "FIXTURE", 0.26, 0.34),
    OperationSpec("G2F", OP_NAMES[3], "GEAR", "FIXTURE", 0.22, 0.32),
    OperationSpec("F2P", OP_NAMES[4], "FIXTURE", "PRESS", 0.28, 0.34),
    OperationSpec("B2P", OP_NAMES[5], "BB", "PRESS", 0.20, 0.34),
    OperationSpec("P2O", OP_NAMES[6], "PRESS", "OUT", 0.26, 0.36),
)


@dataclass(frozen=True)
class ModelParams:
    """Assumptions that are deliberately explicit so a supervisor can challenge them."""

    units: int = 6
    seed: int = 2026
    tool_length_m: float = 0.085
    tool_mass_kg: float = 0.55
    max_payload_kg: float = 3.0
    press_cycle_a_s: float = 6.2
    press_cycle_b_s: float = 7.0
    # Two holding nests at F decouple completed press A jobs from the next load.
    fixture_capacity: int = 2
    service_contact_s: float = 0.18
    # Used only to break ties between schedules with almost identical makespan.
    travel_weight: float = 0.04
    # Optional penalty for mean unit flow time; zero is the pure throughput study.
    flow_weight: float = 0.0
    quality_loss: float = 0.0
    planned_break_s: float = 0.0

    def as_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class GAConfig:
    population: int = 80
    generations: int = 140
    elite: int = 4
    tournament: int = 3
    crossover_rate: float = 0.9
    mutation_rate: float = 0.30
    stagnation: int = 0
    seed: int = 2026

    def as_dict(self) -> dict:
        return asdict(self)


def model_snapshot() -> dict:
    """Serialisable description written with every experiment bundle."""
    return {
        "instrument": "ABB IRB 120-3/0.6, single robot, conceptual workstation",
        "dh_rows": [list(x) for x in DH_ROWS],
        "joint_limits_deg": [list(x) for x in JOINT_LIMITS_DEG],
        "joint_velocity_deg_s": list(JOINT_VELOCITY_DEG_S),
        "acceleration_ratio_1_per_s": ACCEL_RATIO_1_PER_S,
        "operations": [asdict(x) for x in OPERATIONS],
        "stations": {k: asdict(v) for k, v in STATIONS.items()},
        "params": ModelParams().as_dict(),
    }
