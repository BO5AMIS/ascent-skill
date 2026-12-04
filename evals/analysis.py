"""Assigned-denominator contrasts and worst-case paired missingness bounds."""
from collections import Counter
import hashlib
import json


def report(m, rows):
    attempts = {r["id"]: r for r in rows}
    cells = []
    for c in m["cells"]:
        row = attempts.get(c["id"], {})
        info = json.loads(row.get("evidence") or "{}")
        cells.append(dict(c, status=row.get("status", "pending"), started=row.get("started"),
                          ended=row.get("ended"), elapsed_seconds=row.get("elapsed"), **info))
    arms = sorted({c["arm"] for c in cells})

    def tally(group):
        return {a: {"passes": sum(c.get("score",{}).get("pass",False) for c in group if c["arm"] == a),
                    "assigned": sum(c["arm"] == a for c in group),
                    "missing": sum(c["arm"] == a and "score" not in c for c in group)} for a in arms}

    def contrast(candidate, baseline):
        pairs = {}
        for c in cells:
            pairs.setdefault((c["family"], c["provider"], c["rep"]), {})[c["arm"]] = c.get("score",{}).get("pass")
        wins = losses = ties = incomplete = low = high = observed = 0
        for pair in pairs.values():
            a, b = pair[candidate], pair[baseline]
            observed += int(bool(a)) - int(bool(b))
            low += int(bool(a)) - int(b is not False)
            high += int(a is not False) - int(bool(b))
            if a is None or b is None:
                incomplete += 1
            elif a == b:
                ties += 1
            elif a:
                wins += 1
            else:
                losses += 1
        factor = 100 / len(pairs)
        return {"assigned_pairs": len(pairs), "paired_wins": wins, "paired_losses": losses,
                "paired_ties": ties, "incomplete_pairs": incomplete, "assigned_difference_pp": observed*factor,
                "bounds_pp": [low*factor, high*factor]}

    result = {"phase": m["phase"], "freeze_sha256": hashlib.sha256(json.dumps(m, sort_keys=True,
              separators=(",",":")).encode()).hexdigest(), "manifest": m, "arms": tally(cells),
              "by_family": {}, "by_provider": {}, "contrasts": {}, "cells": cells,
              "status_counts": dict(Counter(c["status"] for c in cells)),
              "observed_incremental_cost_usd": None, "external_development_starts": 5}
    for key in ("family","provider"):
        for name in sorted({c[key] for c in cells}):
            result["by_"+key][name] = tally([c for c in cells if c[key] == name])
    for a,b in (("C","A"),("B","A"),("C","B")):
        if a in arms and b in arms:
            result["contrasts"][a+"-"+b] = contrast(a,b)
    lo, hi = result["contrasts"].get("C-A", {"bounds_pp":[-100,100]})["bounds_pp"]
    result["interpretation"] = ("development only" if m["phase"] != "final" else
        "inconclusive pending critical review" if any(c.get("score",{}).get("critical_review") for c in cells) else
        "inconclusive under missingness" if lo < 15 <= hi else
        "pilot threshold reached" if lo >= 15 else "pilot threshold not reached")
    return result
