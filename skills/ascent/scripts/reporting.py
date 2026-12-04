"""Derive portable reports from a consistent ledger snapshot."""
import html
import json
import re

from ledger import snapshot


def value(text):
    return json.dumps(text, ensure_ascii=True, indent=2, allow_nan=False)


def fence(text):
    longest = max((len(x) for x in re.findall(r"~+", text)), default=0)
    marker = "~" * max(3, longest + 1)
    return f"{marker}json\n{text}\n{marker}"


def render(state, fmt):
    status = snapshot(state)
    records = list(state["attempts"].values())
    checkpoints = [e for e in state["events"] if e["event"] == "checkpoint"]
    if fmt == "json":
        return value(dict(status=status, contract=state["contract"], attempts=records,
                          checkpoints=checkpoints, events=state["events"])) + "\n"
    headings = ["Attempt", "Kind", "Decision", "Median", "Gain vs champion", "Gain (%)", "Range gap"]
    rows = []
    for attempt in records:
        receipt = attempt.get("receipt", {})
        comp = receipt.get("comparisons", {}).get("champion", {})
        rows.append([str(v) for v in (attempt["id"], attempt["kind"],
                    receipt.get("decision", attempt["state"]), receipt.get("median", "—"),
                    comp.get("median_gain", "—"),
                    format(comp["relative_gain_percent"], ".2f") if comp.get("relative_gain_percent") is not None else "n/a",
                    comp.get("conservative_gain", "—"))])
    sections = [("Run status", status), ("Frozen contract", state["contract"])]
    sections += [(f"Attempt {a['id']}", a) for a in records]
    sections.append(("Checkpoints", checkpoints))
    if fmt == "markdown":
        table = ["| " + " | ".join(row) + " |" for row in [headings, ["---"] * len(headings), *rows]]
        return "# ASCENT research report\n\n" + "\n".join(table) + "\n\n" + "\n\n".join(
            f"## {title}\n\n{fence(value(data))}" for title, data in sections) + "\n"
    def cells(tag, row):
        return "<tr>" + "".join(f"<{tag}>{html.escape(v)}</{tag}>" for v in row) + "</tr>"
    body = "".join(f"<section><h2>{title}</h2><pre>{html.escape(value(data))}</pre></section>"
                   for title, data in sections)
    return (
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">'
        '<title>ASCENT research report</title><style>'
        'body{font:16px system-ui;max-width:75rem;margin:2rem auto;padding:0 1rem;color:#162e39}'
        'table{border-collapse:collapse}th,td{padding:.4rem .7rem;border:1px solid #a9b6bb;text-align:left}'
        'pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#eef3f4;padding:1rem}'
        '</style><main><h1>ASCENT research report</h1><table><thead>' +
        cells("th", headings) + '</thead><tbody>' + ''.join(cells("td", r) for r in rows) +
        '</tbody></table>' + body + '</main></html>\n')
