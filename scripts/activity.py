"""
Draws your GitHub contribution graph as a reneeOS window (light + dark).

GitHub Actions runs this every day. It saves two images into a folder called dist/.
Run it yourself with no token to see a demo using random numbers:
    python3 scripts/activity.py
"""
import base64
import datetime
import json
import os
import random
import urllib.request

USERNAME = "reneechiang"

THEMES = {
    "light": dict(desk="#AFCBEE", dot="#9DBCE6", win="#F7F3EA", border="#2E3A59", hi="#FFFFFF", lo="#B8B0A3",
                  t1="#3D6DB5", t2="#8DB0E6", ink="#2E3A59", sub="#6B7696", ok="#2F9A6E",
                  cells=["#E4E9F2", "#F7C6D7", "#EE9BB8", "#E5739A", "#C24F79"]),
    "dark": dict(desk="#121831", dot="#1C2547", win="#1E2541", border="#070A17", hi="#3B4672", lo="#0B1024",
                 t1="#5B7BDA", t2="#27377A", ink="#E6ECFF", sub="#9AA6CF", ok="#7EE0B0",
                 cells=["#283157", "#6E2F4D", "#A8476E", "#D9668F", "#FF9EC0"]),
}
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def get_days():
    """Returns (total, list of (date, level)). Uses random demo data if there's no token."""
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        today = datetime.date.today()
        days = [(today - datetime.timedelta(days=i), random.choice([0, 0, 0, 1, 1, 2, 3, 4])) for i in range(364, -1, -1)]
        return 247, days

    query = """query($login: String!) { user(login: $login) { contributionsCollection { contributionCalendar {
        totalContributions weeks { contributionDays { date contributionLevel } } } } } }"""
    body = json.dumps({"query": query, "variables": {"login": USERNAME}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body,
                                 headers={"Authorization": f"bearer {token}"})
    data = json.load(urllib.request.urlopen(req))
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = []
    for week in cal["weeks"]:
        for d in week["contributionDays"]:
            days.append((datetime.date.fromisoformat(d["date"]), LEVELS[d["contributionLevel"]]))
    return cal["totalContributions"], days


def bevel(x, y, w, h, t, fill, inset=False):
    hi, lo = (t["lo"], t["hi"]) if inset else (t["hi"], t["lo"])
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"/>'
            f'<path d="M{x} {y+h} V{y} H{x+w}" stroke="{hi}" stroke-width="2" fill="none"/>'
            f'<path d="M{x} {y+h} H{x+w} V{y}" stroke="{lo}" stroke-width="2" fill="none"/>')


def draw(t, total, days, font_b64):
    W, H = 840, 270
    x, y, w, h = 24, 20, 792, 228
    cell, gap = 11, 3
    out = []

    # desktop background
    out.append(f'<defs><pattern id="d" width="16" height="16" patternUnits="userSpaceOnUse">'
               f'<circle cx="2" cy="2" r="1.3" fill="{t["dot"]}"/></pattern>'
               f'<linearGradient id="tb"><stop offset="0" stop-color="{t["t1"]}"/><stop offset="1" stop-color="{t["t2"]}"/></linearGradient>'
               f'<clipPath id="c"><rect width="{W}" height="{H}" rx="16"/></clipPath></defs>')
    out.append(f'<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="{t["desk"]}"/><rect width="{W}" height="{H}" fill="url(#d)"/>')

    # window frame + title bar
    out.append(f'<rect x="{x+5}" y="{y+5}" width="{w}" height="{h}" fill="{t["border"]}" opacity=".25"/>')
    out.append(f'<rect x="{x-1}" y="{y-1}" width="{w+2}" height="{h+2}" fill="{t["border"]}"/>')
    out.append(bevel(x, y, w, h, t, t["win"]))
    out.append(f'<rect x="{x+4}" y="{y+4}" width="{w-8}" height="24" fill="url(#tb)"/>')
    out.append(f'<text x="{x+12}" y="{y+22}" font-size="21" fill="#FFFFFF">activity.exe</text>')
    for i in range(3):
        out.append(bevel(x + w - 70 + i * 22, y + 7, 18, 17, t, t["win"]))
    out.append(f'<rect x="{x+w-65}" y="{y+18}" width="8" height="2" fill="{t["ink"]}"/>')
    out.append(f'<rect x="{x+w-43.5}" y="{y+10.5}" width="9" height="8" fill="none" stroke="{t["ink"]}" stroke-width="1.6"/>')
    out.append(f'<path d="M{x+w-21} {y+11} l8 8 m0 -8 l-8 8" stroke="{t["ink"]}" stroke-width="2"/>')

    # heading line with a blinking cursor
    line = f"> {total} contributions in the last year"
    out.append(f'<text x="{x+22}" y="{y+60}" font-size="21" fill="{t["ink"]}">{line}</text>')
    out.append(f'<rect class="blink" x="{x+26+len(line)*8.4}" y="{y+45}" width="8" height="17" fill="{t["ok"]}"/>')

    # contribution grid: one column per week, Sunday at the top
    start = days[0][0] - datetime.timedelta(days=(days[0][0].weekday() + 1) % 7)  # the Sunday before day one
    weeks = (days[-1][0] - start).days // 7 + 1
    grid_x = x + (w - (weeks * (cell + gap) - gap)) / 2  # center the grid in the window
    grid_y = y + 92
    last_label_week = -10
    for date, level in days:
        week = (date - start).days // 7
        row = (date.weekday() + 1) % 7
        cx = grid_x + week * (cell + gap)
        out.append(f'<rect x="{cx}" y="{grid_y + row*(cell+gap)}" width="{cell}" height="{cell}" fill="{t["cells"][level]}"/>')
        if date.day == 1 and week - last_label_week > 2:  # month labels
            out.append(f'<text x="{cx}" y="{grid_y-8}" font-size="17" fill="{t["sub"]}">{date.strftime("%b")}</text>')
            last_label_week = week

    # legend
    lx = x + w - 25 - 5 * (cell + gap) - 40
    ly = grid_y + 7 * (cell + gap) + 14
    out.append(f'<text x="{lx-38}" y="{ly+10}" font-size="17" fill="{t["sub"]}">less</text>')
    for i, c in enumerate(t["cells"]):
        out.append(f'<rect x="{lx + i*(cell+gap)}" y="{ly}" width="{cell}" height="{cell}" fill="{c}"/>')
    out.append(f'<text x="{lx + 5*(cell+gap) + 4}" y="{ly+10}" font-size="17" fill="{t["sub"]}">more</text>')
    out.append(f'<text x="{x+22}" y="{ly+10}" font-size="17" fill="{t["sub"]}">updated {datetime.date.today():%b %d, %Y}</text>')
    out.append("</g>")

    style = (f"@font-face{{font-family:'VT323';src:url(data:font/woff2;base64,{font_b64}) format('woff2');}}"
             "text{font-family:'VT323',monospace}"
             ".blink{animation:blink 1s steps(1) infinite}@keyframes blink{50%{opacity:0}}"
             "@media (prefers-reduced-motion: reduce){.blink{animation:none}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img">'
            f'<title>{total} GitHub contributions in the last year</title><style>{style}</style>{"".join(out)}</svg>')


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "vt323.woff2"), "rb") as f:
        font_b64 = base64.b64encode(f.read()).decode()
    total, days = get_days()
    os.makedirs("dist", exist_ok=True)
    for name, theme in THEMES.items():
        with open(f"dist/activity-{name}.svg", "w") as f:
            f.write(draw(theme, total, days, font_b64))
    print(f"Saved dist/activity-light.svg and dist/activity-dark.svg ({total} contributions)")


if __name__ == "__main__":
    main()
