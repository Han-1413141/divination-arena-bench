"""Accuracy over observed events, linked groups and independent sources.

Identifiers for the groups come only from publication metadata. Gold labels
and model responses must never influence selection of a group representative.
"""
from collections import defaultdict
from hashlib import sha256
from statistics import fmean


def components(aliases):
    """Connect records sharing a group even when they have multiple aliases."""
    parent = {item: item for item in aliases}

    def find(item):
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    owners = {}
    for item, groups in sorted(aliases.items()):
        if not groups or any(not isinstance(g, str) or not g.strip() for g in groups):
            raise ValueError("Unidentified group")
        for group in groups:
            left, right = find(item), find(owners.setdefault(group, item))
            parent[max(left, right)] = min(left, right)
    return {item: find(item) for item in sorted(parent)}


def one_per_group(group_by_event, version):
    representatives = {}
    for event, group in sorted(group_by_event.items()):
        rank = sha256((version + "|one-per-group|" + event).encode()).hexdigest()
        representatives[group] = min(representatives.get(group, (rank, event)), (rank, event))
    return sorted(event for _, event in representatives.values())


def summarize_groups(observations, group_by_event, version):
    """Each observation is 1 (hit), 0 (miss) or None (not yet decided)."""
    if not observations or observations.keys() != group_by_event.keys():
        raise ValueError("Outcome and grouping scopes differ")
    if not all(v in (None, 0, 1) for v in observations.values()):
        raise ValueError("Unexpected state")
    cells = defaultdict(list)
    for case, group in group_by_event.items():
        cells[group].append(observations[case])
    chosen = one_per_group(group_by_event, version)
    scores = [observations[i] for i in chosen]
    done = all(x is not None for x in observations.values())
    return {
        "groups": len(cells),
        "largest_group": max(map(len, cells.values())),
        "completed_groups": sum(None not in values for values in cells.values()),
        "group_macro_accuracy": fmean(fmean(v) for v in cells.values()) if done else None,
        "one_per_group_completed": len(scores) - scores.count(None),
        "one_per_group_accuracy": fmean(scores) if done else None,
    }


def robustness(records, statuses, final, providers, orders, version, fields):
    """Compute equal-weight sensitivity estimates without counting repeated views."""
    rows = []
    for track in sorted({r["track"] for r in records.values()}):
        for provider in providers:
            for order in orders:
                relevant = {key: row for key, row in records.items()
                            if key[0] == provider and key[-1] == order and row["track"] == track}
                observed = {row["event_id"]: int(statuses[k] == "correct") if statuses[k] in final else None
                            for k, row in relevant.items()}
                if len(observed) != len(relevant):
                    raise ValueError("Duplicate event within view")
                for field in fields:
                    groups = {row["event_id"]: row[field] for row in relevant.values()}
                    result = summarize_groups(observed, groups, version)
                    rows.append(dict(provider=provider, order=order, track=track, grouping=field,
                                     planned=len(observed), **result))
    return rows
