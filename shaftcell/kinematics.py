"""Forward kinematics and conservative, stop-to-stop PTP time estimates."""

from __future__ import annotations

from math import cos, pi, sin, sqrt
from typing import Dict, Iterable, List, Sequence, Tuple

import numpy as np

from .config import (
    ACCEL_RATIO_1_PER_S,
    DH_ROWS,
    JOINT_LIMITS_DEG,
    JOINT_VELOCITY_DEG_S,
    STATIONS,
)

Q_LIMITS = np.deg2rad(np.asarray(JOINT_LIMITS_DEG, dtype=float))
V_MAX = np.deg2rad(np.asarray(JOINT_VELOCITY_DEG_S, dtype=float))
A_MAX = V_MAX * ACCEL_RATIO_1_PER_S


def _dh(theta: float, d: float, a: float, alpha: float) -> np.ndarray:
    """Standard DH matrix A_i = Rz(theta) Tz(d) Tx(a) Rx(alpha)."""
    ct, st, ca, sa = cos(theta), sin(theta), cos(alpha), sin(alpha)
    return np.array(
        [
            [ct, -st * ca, st * sa, a * ct],
            [st, ct * ca, -ct * sa, a * st],
            [0.0, sa, ca, d],
            [0.0, 0.0, 0.0, 1.0],
        ],
        dtype=float,
    )


def q_from_deg(q_deg: Sequence[float]) -> np.ndarray:
    return np.deg2rad(np.asarray(q_deg, dtype=float))


def forward_kinematics(q_rad: Sequence[float], tool_length_m: float = 0.0) -> np.ndarray:
    """Return the flange (or tool) pose. Tool +z is the approach direction."""
    q = np.asarray(q_rad, dtype=float)
    if q.shape != (6,):
        raise ValueError("q_rad must contain six joint angles")
    t = np.eye(4)
    for qi, (d, a, alpha, offset) in zip(q, DH_ROWS):
        t = t @ _dh(float(qi) + offset, d, a, alpha)
    if tool_length_m:
        t = t @ np.array(
            [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, tool_length_m], [0, 0, 0, 1]],
            dtype=float,
        )
    return t


def tool_tip(q_rad: Sequence[float], tool_length_m: float = 0.085) -> np.ndarray:
    return forward_kinematics(q_rad, tool_length_m)[:3, 3]


def joint_margin_deg(q_rad: Sequence[float]) -> np.ndarray:
    """Signed distance (degrees) from each joint to its nearest position limit."""
    q = np.asarray(q_rad, dtype=float)
    lo, hi = Q_LIMITS[:, 0], Q_LIMITS[:, 1]
    return np.rad2deg(np.minimum(q - lo, hi - q))


def within_joint_limits(q_rad: Sequence[float]) -> bool:
    q = np.asarray(q_rad, dtype=float)
    return bool(np.all(q >= Q_LIMITS[:, 0] - 1e-12) and np.all(q <= Q_LIMITS[:, 1] + 1e-12))


def trapezoid_time(delta: float, vmax: float, amax: float) -> Tuple[float, float]:
    """Minimum rest-to-rest time and peak speed for one joint.

    The motion is a symmetric trapezoidal velocity profile, or a triangle when the
    displacement is too short to reach the rated speed. No jerk limit is applied.
    """
    delta = abs(float(delta))
    if delta < 1e-12:
        return 0.0, 0.0
    if vmax <= 0 or amax <= 0:
        raise ValueError("speed and acceleration limits must be positive")
    if delta <= vmax * vmax / amax:
        peak = sqrt(delta * amax)
        return 2.0 * peak / amax, peak
    return delta / vmax + vmax / amax, vmax


def synchronized_move_time(q0_rad: Sequence[float], q1_rad: Sequence[float]) -> float:
    """Stop-to-stop time of a synchronised PTP move, the maximum across axes."""
    dq = np.abs(np.asarray(q1_rad, dtype=float) - np.asarray(q0_rad, dtype=float))
    return max(float(trapezoid_time(d, v, a)[0]) for d, v, a in zip(dq, V_MAX, A_MAX))


def joint_seconds(q0_rad: Sequence[float], q1_rad: Sequence[float]) -> float:
    """Sum of independently timed axis moves; a relative 'joint effort' indicator."""
    dq = np.abs(np.asarray(q1_rad, dtype=float) - np.asarray(q0_rad, dtype=float))
    return float(sum(trapezoid_time(d, v, a)[0] for d, v, a in zip(dq, V_MAX, A_MAX)))


def interpolate_joint_path(
    q0_rad: Sequence[float], q1_rad: Sequence[float], samples: int = 21
) -> np.ndarray:
    q0, q1 = np.asarray(q0_rad, dtype=float), np.asarray(q1_rad, dtype=float)
    s = np.linspace(0.0, 1.0, samples)[:, None]
    return q0[None, :] * (1.0 - s) + q1[None, :] * s


def clearance_and_length(
    q0_rad: Sequence[float], q1_rad: Sequence[float], tool_length_m: float
) -> Dict[str, float]:
    """Sample tool-tip Z clearance and Cartesian path length for a joint-space segment."""
    qs = interpolate_joint_path(q0_rad, q1_rad, samples=25)
    tips = np.asarray([tool_tip(q, tool_length_m) for q in qs])
    return {
        "min_tip_z_m": float(tips[:, 2].min()),
        "tip_path_m": float(np.linalg.norm(np.diff(tips, axis=0), axis=1).sum()),
        "max_radius_m": float(np.hypot(tips[:, 0], tips[:, 1]).max()),
    }


def all_segment_clearances(tool_length_m: float = 0.085) -> List[Dict[str, float]]:
    """Safety screening of every raised-to-raised transfer in the model."""
    rows: List[Dict[str, float]] = []
    for a, sa in STATIONS.items():
        for b, sb in STATIONS.items():
            if a == b:
                continue
            stats = clearance_and_length(
                q_from_deg(sa.approach_deg), q_from_deg(sb.approach_deg), tool_length_m
            )
            rows.append({"from": a, "to": b, **stats})
    return rows


def kinematic_checks(tool_length_m: float = 0.085) -> Dict[str, object]:
    """Known-answer checks and safety margins used by both tests and the CLI."""
    zero = forward_kinematics(np.zeros(6))
    flange_error = float(np.linalg.norm(zero[:3, 3] - np.array([0.374, 0.0, 0.630])))
    station_rows: List[dict] = []
    for name, st in STATIONS.items():
        qc, qa = q_from_deg(st.contact_deg), q_from_deg(st.approach_deg)
        tc, ta = tool_tip(qc, tool_length_m), tool_tip(qa, tool_length_m)
        station_rows.append(
            {
                "station": name,
                "contact_tip": [round(float(x), 4) for x in tc],
                "approach_tip": [round(float(x), 4) for x in ta],
                "expected_tip": list(st.tip_xyz_m),
                "contact_error_m": float(np.linalg.norm(tc - np.asarray(st.tip_xyz_m))),
                "min_contact_margin_deg": float(joint_margin_deg(qc).min()),
                "min_approach_margin_deg": float(joint_margin_deg(qa).min()),
                "within_limits": bool(within_joint_limits(qc) and within_joint_limits(qa)),
            }
        )
    segments = all_segment_clearances(tool_length_m)
    return {
        "flange_zero_position_m": [float(x) for x in zero[:3, 3]],
        "published_zero_flange_position_m": [0.374, 0.0, 0.630],
        "flange_zero_error_m": flange_error,
        "stations": station_rows,
        "min_transfer_clearance_m": min(x["min_tip_z_m"] for x in segments),
        "max_transfer_radius_m": max(x["max_radius_m"] for x in segments),
        "min_joint_margin_deg": min(
            min(x["min_contact_margin_deg"], x["min_approach_margin_deg"])
            for x in station_rows
        ),
    }
