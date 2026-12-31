"""
STEP 8 - Check that every result quoted in GUIDE.md matches the outputs, then
rebuild GUIDE.html. If a number changes (say you change a weight), this tells
you which lines of the guide are now out of date.

Run:  python scripts/08_check_guide_numbers.py
"""
from pathlib import Path
import csv
import sys

KIT = Path(__file__).resolve().parent.parent
OUT = KIT / "outputs"


def rows(name):
    with open(OUT / name) as fh:
        return [r for r in csv.reader(fh) if r]


def kv(name):
    return {r[0]: r[1] for r in rows(name)[1:] if len(r) >= 2}


def expected():
    exp = []
    cls = rows("class_area_summary.csv")
    data = [r for r in cls[1:] if r[0].isdigit()]
    for r in data:
        exp.append(f"| {r[1]} | {float(r[2]):.1f} | {float(r[3]):.1f} |")
    land = sum(float(r[2]) for r in data)
    exp.append(f"{land:.0f} km²")
    built_hv = float(data[3][4]) + float(data[4][4])
    built_all = sum(float(r[4]) for r in data)
    exp.append(f"**{built_hv:.0f} km² of {built_all:.0f} km² ({100 * built_hv / built_all:.0f}%)**")

    v = kv("validation_summary.csv")
    exp += [f"{float(v['pct_all_land_high_or_very_high']):.1f}%",
            f"**{float(v['pct_report_circles_high_or_very_high']):.1f}%**",
            f"**{float(v['lift']):.2f}**",
            f"**{float(v['auc_combined_score']):.2f}**",
            f"**{float(v['auc_combined_score_built_up_only']):.2f}**"]

    w = rows("ahp_weights.csv")
    weights = [float(r[1]) for r in w[1:6]]
    exp.append("**" + ", ".join(f"{x:.3f}" for x in weights) + "**")
    exp.append("**" + ", ".join(f"{x:.2f}" for x in weights) + "**")
    extra = {r[0]: float(r[1]) for r in w if r[0] in ("lambda_max", "consistency_ratio")}
    exp += [f"**{extra['lambda_max']:.3f}**", f"CR = CI / 1.12 = **{extra['consistency_ratio']:.3f}**"]

    roads = rows("road_exposure.csv")[1:]
    major = float(roads[0][5]) + float(roads[0][6])
    district = float(roads[1][5]) + float(roads[1][6])
    exp += [f"**{major:.0f} km of major road**", f"**{district:.0f} km of district road**"]

    cr = rows("road_river_crossings.csv")
    pi = cr[0].index("priority")
    n_a = sum(1 for r in cr[1:] if r[pi].startswith("A"))
    exp += [f"**{len(cr) - 1}**", f"**{n_a} priority A crossings**"]
    for r in rows("class_profile.csv")[1:]:
        exp.append(f"| {r[0]} | {float(r[1]):.1f} m | {int(r[2]):,} m | {int(r[3]):,} m | {int(r[4])}% |")

    s = rows("site_screening.csv")[1:]
    exp.append(f"near Pallikaranai Marsh = {s[0][1]}; Madipakkam = {s[1][1]}; St. Thomas Mount = {s[2][1]}")

    loc = {r[0]: float(r[3]) for r in rows("validation_localities.csv")[1:]}
    caught = [loc[k] for k in ("Velachery", "Taramani", "Perungudi", "Saidapet", "Pallikaranai")]
    missed = [loc[k] for k in ("Mudichur", "Perungalathur", "Anakaputhur", "Tambaram", "Chennai Airport")]
    exp += [f"| {min(caught):.0f} to {max(caught):.0f} | Caught |",
            f"| Madipakkam | {loc['Madipakkam']:.0f} | Partly |",
            f"| {min(missed):.0f} to {max(missed):.0f} | **Missed** |"]
    return exp


def resume_expected():
    """Numbers quoted in RESUME_AND_INTERVIEW.md."""
    c = [r for r in rows("class_area_summary.csv")[1:] if r[0].isdigit()]
    land = sum(float(r[2]) for r in c)
    built_hv = float(c[3][4]) + float(c[4][4])
    roads = rows("road_exposure.csv")[1:]
    major = float(roads[0][5]) + float(roads[0][6])
    cr = rows("road_river_crossings.csv")
    pi = cr[0].index("priority")
    n_a = sum(1 for r in cr[1:] if r[pi].startswith("A"))
    lift = float(kv("validation_summary.csv")["lift"])
    exp = [f"{land:.0f} km²", f"{built_hv:.0f} km² of built-up land", f"{major:.0f} km of major road",
           f"{len(cr) - 1} road-river crossings", f"{n_a} bridges and culverts"]
    if 1.8 <= lift <= 2.3:
        exp.append("twice as likely")
    return exp


def method_checks(guide):
    """The reclassification tables, weights and class breaks typed in GUIDE.md
    must be exactly the ones the scripts use (Round 6 fix)."""
    import importlib.util
    import re
    spec = importlib.util.spec_from_file_location("ov", KIT / "scripts" / "04_reclassify_and_overlay.py")
    ov = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ov)
    problems = []

    def table_after(header):
        i = guide.index(header)
        rows_ = []
        for line in guide[i:].splitlines()[1:]:
            if line.startswith("|") and not line.startswith("|---") and not line.startswith("| Min"):
                rows_.append([c.strip() for c in line.strip("|").split("|")])
            elif rows_ and not line.startswith("|"):
                break
        return rows_

    headers = {"elevation": "**Ground elevation**", "dist_rivers": "**Distance to rivers and canals**",
               "dist_water": "**Distance to lakes and tanks**", "slope": "**Slope** (`slope`"}
    for f, h in headers.items():
        rows_ = table_after(h)
        rules = ov.RULES[f][1]
        uppers = [float(r[1]) for r in rows_]
        scores = [int(r[2]) for r in rows_]
        want_up = [u for u, _ in rules[:-1]]
        if uppers[:-1] != want_up or scores != [sc for _, sc in rules]:
            problems.append(f"{f} table in guide {list(zip(uppers, scores))} vs script {rules}")
    lc_rows = table_after("**Land cover** (")
    lc = {int(r[0]): int(r[2]) for r in lc_rows}
    if lc != ov.LANDCOVER_SCORE:
        problems.append(f"land cover table {lc} vs script {ov.LANDCOVER_SCORE}")
    w = {m[1]: float(m[0]) for m in re.findall(r'([0-9.]+)\*"score_(\w+)@1"', guide)}
    script_w = ov.load_weights()
    if w != script_w:
        problems.append(f"weights in F1 {w} vs script {script_w}")
    br = [float(r[1]) for r in table_after("**F2. Five classes.**")][:-1]
    if br != ov.BREAKS:
        problems.append(f"class breaks {br} vs script {ov.BREAKS}")
    print("method tables, weights and breaks in guide:", "OK" if not problems else problems)
    return problems


def build_html():
    import markdown
    md = (KIT / "GUIDE.md").read_text()
    body = markdown.markdown(md, extensions=["tables", "fenced_code"])
    css = ("body{font-family:Segoe UI,Arial,sans-serif;max-width:880px;margin:2em auto;padding:0 1em;"
           "line-height:1.55;color:#222}table{border-collapse:collapse;margin:1em 0}"
           "th,td{border:1px solid #bbb;padding:4px 9px;text-align:left}th{background:#eef3f8}"
           "code{background:#f3f3f3;padding:1px 4px;border-radius:3px}pre{background:#f3f3f3;padding:10px;"
           "overflow-x:auto}blockquote{border-left:4px solid #2b83ba;margin:1em 0;padding:.3em 1em;"
           "background:#f4f9fd}h2{border-bottom:2px solid #ddd;padding-bottom:3px;margin-top:2em}"
           "img{max-width:100%;border:1px solid #ddd}")
    (KIT / "GUIDE.html").write_text(
        "<!DOCTYPE html><html><head><meta charset='utf-8'><title>Flood susceptibility map of south "
        f"Chennai in QGIS</title><style>{css}</style></head><body>{body}</body></html>")
    print("rebuilt GUIDE.html")


def main():
    guide = (KIT / "GUIDE.md").read_text()
    bad = [e for e in expected() if e not in guide]
    for e in expected():
        print(("OK      " if e not in bad else "MISSING ") + e)
    resume = (KIT / "RESUME_AND_INTERVIEW.md").read_text()
    bad_r = [e for e in resume_expected() if e not in resume]
    for e in resume_expected():
        print(("OK      " if e not in bad_r else "MISSING ") + "[resume] " + e)
    bad += bad_r
    bad += method_checks(guide)
    build_html()
    if bad:
        print(f"\n{len(bad)} quoted result(s) do not match the outputs. Update GUIDE.md / RESUME_AND_INTERVIEW.md.")
        sys.exit(1)
    print("\nAll quoted results in GUIDE.md and RESUME_AND_INTERVIEW.md match the outputs.")


if __name__ == "__main__":
    main()
