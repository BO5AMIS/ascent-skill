"""Render an exported T3 pilot JSON report without external services."""
import argparse
import html
import json
from pathlib import Path
from statistics import median


NAMES = {"A": "Ordinary agent", "B": "ASCENT instructions", "C": "ASCENT with scripts available"}


def render(data):
    rows, chart = [], []
    for arm, group in sorted(data["arms"].items()):
        count = group["passes"]
        total = group["assigned"]
        durations = [c["elapsed_seconds"] for c in data["cells"] if c["arm"] == arm and c["elapsed_seconds"] is not None]
        duration = f"{median(durations):.1f}" if durations else "Unavailable"
        chart.append(f'<p>{NAMES[arm]} <b>{count}/{total}</b><br><meter aria-label="{NAMES[arm]} verified passes" min="0" max="{total}" value="{count}"></meter></p>')
        rows.append([NAMES[arm],count,total,group["missing"],duration])

    def table(caption, headings, values):
        cells = "".join("<tr>"+"".join("<td>"+html.escape(str(v))+"</td>" for v in row)+"</tr>" for row in values)
        heads = "".join('<th scope="col">'+h+"</th>" for h in headings)
        return f"<table><caption>{caption}</caption><thead><tr>{heads}</tr></thead><tbody>{cells}</tbody></table>"

    sections = [table("Primary outcome", ["Condition","Pass","Assigned","Missing","Median elapsed (s)"], rows)]
    for field, label in [("by_family","Task family"),("by_provider","Provider")]:
        sections.append(table(label, [label,*NAMES.values()], [
            [name,*[f"{scores[a]['passes']}/{scores[a]['assigned']}" for a in NAMES]]
            for name,scores in sorted(data[field].items())]))
    contrasts = [[name, r["assigned_difference_pp"], r["paired_wins"], r["paired_losses"], r["paired_ties"],
                  r["incomplete_pairs"]] for name,r in data["contrasts"].items()]
    sections.append(table("Matched comparisons", ["Contrast","Difference (pp)","Wins","Losses","Ties","Incomplete"], contrasts))
    trials = [[c["id"],c["status"],c.get("score",{}).get("pass","Unavailable"),
               c.get("score",{}).get("decision","Unavailable"),", ".join(k for k,v in c.get("score",{}).get("checks",{}).items() if not v) or "—"]
              for c in data["cells"]]
    sections.append(table("All assigned trials",["Trial","Status","Frozen pass","Decision","Failed checks"],trials))
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>ASCENT behavioral pilot</title><style>body{font:16px/1.5 system-ui;max-width:70rem;margin:2rem auto;padding:0 1rem;color:#17312f}'
            'table{border-collapse:collapse;width:100%;margin:1.4rem 0}td,th{border-bottom:1px solid #bbc8c7;text-align:left;padding:.3rem}'
            'caption{font-size:1.25rem;font-weight:700;text-align:left}meter{width:min(100%,28rem);height:1.25rem}'
            'main{overflow-x:auto}a{color:#165c5a}</style><main><h1>ASCENT behavioral pilot</h1>'
            '<p>A pass requires the expected research decision and verifiable evidence. Each condition has 16 assigned trials across four synthetic task families and two providers. The preregistered minimum useful gain was 15 percentage points for C over A.</p>'
            + "".join(chart)+ "".join(sections)
            + '<p>Shared-account internal evaluation. The frozen scorer is sensitive to field formatting. '
            '<a href="pilot.md">Interpretation and limitations</a> · <a href="pilot.json">Machine-readable evidence</a></p></main></html>\n')


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("input",type=Path)
    p.add_argument("output",type=Path)
    args = p.parse_args()
    args.output.write_text(render(json.loads(args.input.read_bytes())), encoding="utf-8")
