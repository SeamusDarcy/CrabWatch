"""Accessory picker: which Accessory each Crab wears. Names match the drawings in Crab.qml."""

import hashlib

POOL = [
    "top_hat", "crown", "beanie", "cap", "party_hat",
    "wizard_hat", "halo", "bow", "flower", "headphones",
    "glasses", "sunglasses", "monocle", "bandana", "scarf",
]

# (first day, last day, Accessory) as (month, day); only the oldest open Session wears it,
# so the others stay recognisable.
SEASONAL = [((12, 1), (12, 31), "santa_hat")]


def _slot(key):
    # hashlib, not hash(): hash() is salted per process.
    return int.from_bytes(hashlib.sha256(key.encode()).digest()[:4], "big") % len(POOL)


def for_main_agents(folders, today):
    """One Accessory per Main agent, in Session start order.

    A clash with an earlier Session moves to the next free slot, so older Rows keep theirs.
    """
    taken = []
    for folder in folders:
        start = _slot(folder)
        ring = POOL[start:] + POOL[:start]
        # With more Sessions than Accessories, a clash is unavoidable.
        taken.append(next((name for name in ring if name not in taken), ring[0]))
    season = _seasonal(today)
    if season and taken:
        taken[0] = season
    return taken


def _seasonal(today):
    for first, last, name in SEASONAL:
        if first <= (today.month, today.day) <= last:
            return name
    return None


def for_subagent(main_accessory, agent_id):
    """A stable Accessory for a Subagent that differs from its Main agent's."""
    others = [name for name in POOL if name != main_accessory]
    return others[_slot(agent_id) % len(others)]
