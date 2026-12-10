"""Probe rings embedded after a common equilibrium-holding SVM carrier."""

import numpy as np

from control.energy_probe_design import candidates
from models.energy_saturated_induction import magnetic_quantities
from models.two_level_inverter import switch_events


def holding_plans(estimated, motor):
    current = magnetic_quantities(np.asarray(estimated)[:4], motor)[1][:2]
    target = motor.linear.rs*current
    ring_plans = candidates()
    voltages = ring_plans[0]["voltages"][1:7]
    ids = ring_plans[0]["vectors"][1:7]
    window, carrier_time = 350e-6, 210e-6
    active = []
    if np.linalg.norm(target) > 1e-12:
        for j in range(6):
            index = [j, (j+1) % 6]
            dwell = np.linalg.solve(voltages[index].T, target*window)
            if np.min(dwell) >= -1e-12:
                active = [(ids[k], float(t)) for k, t in zip(index, dwell) if t > 1e-12]
                break
        if not active:
            raise ValueError("holding voltage outside inverter sectors")
    zero_time = carrier_time-sum(t for _, t in active)
    if zero_time < 16e-6:
        raise ValueError("insufficient carrier zero dwell")
    carrier = [(0, zero_time/2)]+active+[(0, zero_time/2)]

    def split(pieces):
        result = []
        for vector, dwell in pieces:
            count = int(np.ceil(dwell/50e-6))
            result.extend([(vector, dwell/count)]*count)
        return result

    carrier = split(carrier)
    lookup = {0: np.zeros(2), **dict(zip(ids, voltages))}
    plans = []
    for p in ring_plans:
        pieces = carrier+[(0, 10e-6)]+[(v, 20e-6) for v in p["vectors"][1:7]]+[(0, 10e-6)]
        vectors = [v for v, _ in pieces]
        dwells = np.array([t for _, t in pieces])
        u = np.array([lookup[v] for v in vectors])
        events = sum(switch_events(a, b) for a, b in zip(vectors[:-1], vectors[1:]))
        plans.append(dict(name=p["name"], vectors=vectors, voltages=u, dwells=dwells,
                          events=events, holding_voltage=target, additional_events=8))
    quiet = dict(plans[0], name="passive", vectors=plans[0]["vectors"].copy(), voltages=plans[0]["voltages"].copy(),
                 additional_events=0)
    quiet["vectors"][-8:] = [0]*8
    quiet["voltages"][-8:] = 0.
    quiet["events"] = sum(switch_events(a, b) for a, b in zip(quiet["vectors"][:-1], quiet["vectors"][1:]))
    return plans, quiet
