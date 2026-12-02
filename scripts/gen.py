#!/usr/bin/env python3
"""Builds the profile cards (dark + light) from live GitHub data."""
import json, math, os, re, urllib.request, html
from datetime import datetime, timezone

USER = "Cybersec-001"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
SANS = "Segoe UI,Helvetica,Arial,sans-serif"
MONO = "Consolas,Menlo,monospace"


def get(url, accept="application/vnd.github+json"):
    h = {"Accept": accept, "User-Agent": "profile-gen"}
    if TOKEN and "api.github.com" in url:
        h["Authorization"] = "Bearer " + TOKEN
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r:
        return r.read().decode()


def api(path):
    return json.loads(get("https://api.github.com" + path))


def esc(s):
    return html.escape(str(s), quote=True)


# ---------- data ----------
user = api(f"/users/{USER}")
repos = [r for r in api(f"/users/{USER}/repos?per_page=100&sort=pushed") if not r["fork"]]
commits_total = json.loads(get(f"https://api.github.com/search/commits?q=author:{USER}"))["total_count"]
stars = sum(r["stargazers_count"] for r in repos)

lang_bytes = {}
for r in repos:
    for k, v in api(f"/repos/{USER}/{r['name']}/languages").items():
        lang_bytes[k] = lang_bytes.get(k, 0) + v
topics = set()
for r in repos:
    topics.update(r.get("topics") or [])

cal = get(f"https://github.com/users/{USER}/contributions", accept="text/html")
days = []
for m in re.finditer(r'data-date="(\d{4}-\d\d-\d\d)"[^>]*data-level="(\d)"', cal):
    days.append((m.group(1), int(m.group(2))))
days.sort()
active = [d for d in days if d[1] > 0]
longest = cur = 0
for _, lv in days:
    cur = cur + 1 if lv > 0 else 0
    longest = max(longest, cur)
# current streak: count back from the latest day (today may still be empty)
cs = 0
seq = days[:]
if seq and seq[-1][1] == 0:
    seq = seq[:-1]
for _, lv in reversed(seq):
    if lv > 0:
        cs += 1
    else:
        break

latest = [r for r in repos if r["name"] != USER][0]
lc = api(f"/repos/{USER}/{latest['name']}/commits?per_page=1")[0]
now_msg = lc["commit"]["message"].splitlines()[0]
now_date = datetime.fromisoformat(lc["commit"]["author"]["date"].replace("Z", "+00:00"))


def ago(dt):
    s = (datetime.now(timezone.utc) - dt).total_seconds()
    if s < 3600:
        return f"{max(1, int(s // 60))} min ago"
    if s < 86400:
        return f"{int(s // 3600)} h ago"
    d = int(s // 86400)
    return "1 day ago" if d == 1 else f"{d} days ago"


# ---------- shared bits ----------
DEFS = ("<defs><linearGradient id='bg' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='#0e1630'/>"
        "<stop offset='1' stop-color='#080c1a'/></linearGradient><linearGradient id='ac' x1='0' x2='1'>"
        "<stop offset='0' stop-color='#ff9a3c'/><stop offset='1' stop-color='#ff6a00'/></linearGradient></defs>")


def card(w, h, body):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}'>{DEFS}"
            f"<rect width='{w}' height='{h}' rx='16' fill='url(#bg)' stroke='#25305a'/>{body}</svg>")


def T(x, y, s, size=13, fill='#fff', weight=None, family=SANS, anchor=None, extra=''):
    a = f" text-anchor='{anchor}'" if anchor else ''
    wt = f" font-weight='{weight}'" if weight else ''
    return f"<text x='{x}' y='{y}'{a} font-family='{family}' font-size='{size}'{wt} fill='{fill}' {extra}>{esc(s)}</text>"


LIGHT = {
    '#0e1630': '#ffffff', '#080c1a': '#f1f5fc', '#25305a': '#cfd8ea', '#111936': '#eef2fb',
    '#1a2347': '#e1e8f7', '#141c3a': '#e4e9f4', '#162049': '#dfe6f6', '#fff': '#0f1a3a',
    '#dbe4ff': '#1c2a55', '#9fb0d9': '#4a5a85', '#6f80b0': '#6b7aa5', '#b8c4e8': '#34446f',
    '#ff9a3c': '#e07410', '#27c93f': '#1a9a2e', '#ffd24d': '#c99400',
}


def light(svg):
    return re.sub(r"#[0-9a-fA-F]{3,6}\b", lambda m: LIGHT.get(m.group(0).lower(), m.group(0)), svg)


def write(name, svg):
    with open(os.path.join(OUT, name + '-dark.svg'), 'w') as f:
        f.write(svg)
    with open(os.path.join(OUT, name + '-light.svg'), 'w') as f:
        f.write(light(svg))


def window_anim(k, n, extra_begin=0.0):
    s, e = k / n, (k + 1) / n
    pts = [(0, 0), (s, 0), (min(s + .02, e), 1), (max(e - .03, s), 1), (e, 0), (1, 0)]
    if k == 0:
        pts = [(0, 1), (e - .03, 1), (e, 0), (1, 0)]
    kt = ';'.join(f"{p[0]:.3f}" for p in pts)
    vals = ';'.join(str(p[1]) for p in pts)
    return kt, vals


# ---------- header (rotating line) ----------
lines = ["I build secure web apps and small security tools.",
         "Auth APIs, OSINT dashboards, a password manager and a Flutter news app.",
         "Currently learning Google Cloud and Power BI."]
g = ''
for i, ln in enumerate(lines):
    kt, vals = window_anim(i, len(lines))
    g += (f"<text x='40' y='160' opacity='0' font-family='{SANS}' font-size='17' fill='#9fb0d9'>{esc(ln)}"
          f"<animate attributeName='opacity' values='{vals}' keyTimes='{kt}' dur='15s' begin='0.8s' repeatCount='indefinite'/></text>")
tpl = open(os.path.join(ROOT, 'data/header.tpl.svg')).read()
write('header', tpl.replace('{{LINES}}', g))

# ---------- intro (rotating typed terminal line) ----------
tl = [("currently learning: ", "Google Cloud, Power BI"),
      ("focus: ", "auth APIs, security tools, clean Python"),
      ("open to: ", "internships and entry-level roles")]
CW = 7.9
typ = ''
cyc = 15.0
for i, (a, b) in enumerate(tl):
    full = a + b
    wpx = len(full) * CW + 4
    kt, vals = window_anim(i, len(tl))
    t0 = i * cyc / len(tl)
    typ += (f"<clipPath id='ty{i}'><rect x='58' y='258' width='0' height='20'>"
            f"<animate attributeName='width' values='0;0;{wpx:.0f};{wpx:.0f};0;0' keyTimes='0;{(t0 + .1) / cyc:.3f};{(t0 + 1.9) / cyc:.3f};{(t0 + 4.6) / cyc:.3f};{(t0 + 4.65) / cyc:.3f};1' "
            f"dur='{cyc}s' begin='5s' repeatCount='indefinite'/></rect></clipPath>")
    typ += (f"<g clip-path='url(#ty{i})'><text x='58' y='272' font-family='{MONO}' font-size='13' fill='#9fb0d9'>"
            f"{esc(a)}<tspan fill='#ff9a3c'>{esc(b)}</tspan></text></g>")
# cursor follows the typed width of each line
xs, kts = [], []
for i, (a, b) in enumerate(tl):
    wpx = len(a + b) * CW + 4
    t0 = i * cyc / len(tl)
    for t, x in ((t0, 58), (t0 + .1, 58), (t0 + 1.9, 58 + wpx), (t0 + 4.6, 58 + wpx)):
        xs.append(x); kts.append(t / cyc)
xs.append(58); kts.append(1.0)
for j in range(1, len(kts)):
    kts[j] = max(kts[j], kts[j - 1])
typ += (f"<text x='40' y='272' font-family='{MONO}' font-size='13' fill='#27c93f' opacity='0'>$"
        f"<animate attributeName='opacity' from='0' to='1' begin='5s' dur='0.3s' fill='freeze'/></text>")
typ += (f"<rect x='58' y='260' width='7' height='14' fill='#ff9a3c' opacity='0'>"
        f"<animate attributeName='x' values='{';'.join(f'{x:.0f}' for x in xs)}' keyTimes='{';'.join(f'{k:.3f}' for k in kts)}' dur='{cyc}s' begin='5s' repeatCount='indefinite'/>"
        f"<animate attributeName='opacity' values='1;1;0;0' dur='1.1s' begin='5s' repeatCount='indefinite'/></rect>")
tpl = open(os.path.join(ROOT, 'data/intro.tpl.svg')).read()
write('intro', tpl.replace('{{TYPING}}', typ))

# ---------- stats (3D log bars) ----------
vals = [("Repos", len(repos), '#ff9a3c'), ("Commits", commits_total, '#4da3ff'), ("Stars", stars, '#ffd24d'),
        ("Followers", user['followers'], '#4dd6a0'), ("Following", user['following'], '#c77dff')]
b = T(24, 34, "GitHub stats", 16, weight=700)
for i, (lab, v, col) in enumerate(vals):
    x = 50 + i * 78
    h = 150 * math.log(v + 1) / math.log(max(commits_total, 10) + 1)
    top = 210 - h
    bd = 0.2 + i * 0.25
    b += (f"<g transform='translate(0,210)'><g><animateTransform attributeName='transform' type='scale' from='1 0' to='1 1' begin='{bd}s' dur='0.7s' fill='freeze' calcMode='spline' keySplines='.2 .8 .2 1' keyTimes='0;1'/>"
          f"<g transform='translate(0,-210)'><polygon points='{x},{top:.0f} {x + 34},{top:.0f} {x + 46},{top - 10:.0f} {x + 12},{top - 10:.0f}' fill='{col}' opacity='.95'/>"
          f"<rect x='{x}' y='{top:.0f}' width='34' height='{h:.0f}' fill='{col}' opacity='.75'/>"
          f"<polygon points='{x + 34},{top:.0f} {x + 46},{top - 10:.0f} {x + 46},200 {x + 34},210' fill='{col}' opacity='.5'/>"
          f"{T(x + 17, top - 18, v, 13, weight=700, anchor='middle')}</g></g></g>")
    b += T(x + 20, 232, lab, 11, '#9fb0d9', anchor='middle')
b += T(416, 34, "log scale, public repos only", 10, '#6f80b0', anchor='end')
write('stats', card(440, 260, b))

# ---------- languages donut ----------
tot = sum(lang_bytes.values())
top = sorted(lang_bytes.items(), key=lambda kv: -kv[1])[:6]
cols = ['#4da3ff', '#ff9a3c', '#c77dff', '#4dd6a0', '#ffd24d', '#ff6b8b']
R = 62
C = 2 * math.pi * R
b = T(24, 34, "Most used languages", 16, weight=700)
acc = 0
for i, (n, v) in enumerate(top):
    frac = v / tot
    ln = C * frac
    rot = -90 + 360 * acc / tot
    b += (f"<circle cx='110' cy='140' r='{R}' fill='none' stroke='{cols[i]}' stroke-width='26' stroke-dasharray='0 {C:.1f}' transform='rotate({rot:.1f} 110 140)'>"
          f"<animate attributeName='stroke-dasharray' from='0 {C:.1f}' to='{max(ln - 1.5, .5):.1f} {C:.1f}' begin='{0.2 + i * .35}s' dur='0.7s' fill='freeze'/></circle>")
    acc += v
    y = 84 + i * 26
    b += f"<rect x='230' y='{y - 10}' width='12' height='12' rx='3' fill='{cols[i]}'/>"
    b += T(250, y, n, 13, '#dbe4ff') + T(416, y, f"{100 * v / tot:.1f}%", 13, '#9fb0d9', anchor='end')
b += T(416, 244, "by bytes, public repos", 10, '#6f80b0', anchor='end')
write('languages', card(440, 260, b))

# ---------- contribution heatmap ----------
LV = ['#141c3a', '#1f5d3a', '#2f9e5a', '#7bd14f', '#d5f24a']
first = datetime.strptime(days[0][0], '%Y-%m-%d')
wk0 = (first.weekday() + 1) % 7  # sunday-first
n = len(days)
cols_n = (n + wk0 + 6) // 7
pitch = 820 / cols_n
cell = pitch - 3
b = T(40, 36, "Contributions", 16, weight=700)
b += T(860, 36, f"{commits_total} public commits · {len(active)} active days in the last year · longest streak {longest} · current {cs}", 13, '#9fb0d9', anchor='end')
last_m = None
for i, (d, lv) in enumerate(days):
    idx = i + wk0
    c, r = idx // 7, idx % 7
    dt = datetime.strptime(d, '%Y-%m-%d')
    if dt.month != last_m and r == 0 and dt.day <= 7 and c >= 2:
        b += T(40 + c * pitch, 74, dt.strftime('%b'), 11, '#6f80b0')
        last_m = dt.month
    b += (f"<rect x='{40 + c * pitch:.1f}' y='{86 + r * 17}' width='{cell:.1f}' height='14' rx='3' fill='{LV[lv]}' opacity='0'>"
          f"<animate attributeName='opacity' from='0' to='1' begin='{c * 0.05:.2f}s' dur='0.3s' fill='freeze'/></rect>")
write('activity', card(900, 230, b))

# ---------- now building ----------
lang = latest.get('language') or ''
b = (f"<circle cx='48' cy='44' r='6' fill='#27c93f'><animate attributeName='r' values='5;8;5' dur='1.8s' repeatCount='indefinite'/>"
     f"<animate attributeName='opacity' values='1;.4;1' dur='1.8s' repeatCount='indefinite'/></circle>")
b += T(64, 49, "NOW BUILDING", 13, '#27c93f', weight=700, extra="letter-spacing='3'")
b += T(860, 49, f"updated {ago(now_date)}", 12, '#6f80b0', anchor='end')
b += T(40, 88, latest['name'], 24, weight=800)
b += T(40, 116, "last commit: " + (now_msg[:90] + ('...' if len(now_msg) > 90 else '')), 13, '#9fb0d9', family=MONO)
if lang:
    b += T(860, 88, lang, 13, '#ff9a3c', anchor='end', family=MONO)
write('now', card(900, 140, b))

# ---------- envguard terminal ----------
def read_scan(name):
    p = os.path.join(ROOT, 'data', name)
    return [l.rstrip() for l in open(p).read().splitlines() if l.strip()] if os.path.exists(p) else []


rows = [("$ envguard check .", '#27c93f', 'cmd')]
rows += [(l, '#9fb0d9', 'out') for l in read_scan('scan_self.txt')]
rows += [("$ envguard check ./demo   # demo project with planted problems", '#27c93f', 'cmd')]
for l in read_scan('scan_demo.txt'):
    col = '#ff6b6b' if l.startswith('ERROR') else '#ffd24d' if l.startswith('WARN') else '#9fb0d9'
    rows.append((l, col, 'out'))
H = 74 + 22 * len(rows)
b = ("<circle cx='46' cy='36' r='5' fill='#ff5f56'/><circle cx='64' cy='36' r='5' fill='#ffbd2e'/><circle cx='82' cy='36' r='5' fill='#27c93f'/>"
     + T(110, 41, "envguard, real scan output", 13, '#6f80b0', family=MONO))
b += T(860, 41, "github.com/Cybersec-001/envguard", 12, '#6f80b0', anchor='end', family=MONO)
t = 0.6
for i, (txt, col, kind) in enumerate(rows):
    y = 76 + i * 22
    wpx = len(txt) * 7.6
    if kind == 'cmd':
        b += (f"<clipPath id='sc{i}'><rect x='40' y='{y - 15}' width='0' height='20'><animate attributeName='width' from='0' to='{wpx:.0f}' begin='{t:.2f}s' dur='{max(.6, len(txt) * .03):.2f}s' fill='freeze'/></rect></clipPath>"
              f"<g clip-path='url(#sc{i})'>{T(40, y, txt, 13, col, family=MONO)}</g>")
        t += max(.6, len(txt) * .03) + .3
    else:
        b += (f"<g opacity='0'><animate attributeName='opacity' from='0' to='1' begin='{t:.2f}s' dur='0.2s' fill='freeze'/>"
              f"{T(40, y, txt, 13, col, family=MONO)}</g>")
        t += 0.25
b += (f"<rect x='40' y='{76 + len(rows) * 22 - 14}' width='7' height='14' fill='#ff9a3c'>"
      f"<animate attributeName='opacity' values='1;1;0;0' dur='1.1s' begin='{t:.2f}s' repeatCount='indefinite'/></rect>")
write('scan', card(900, H, b))

# ---------- skills orbit ----------
RINGS = [  # (rx, ry, seconds per lap, items)
    (130, 45, 24, [("FastAPI", {'fastapi'}), ("Flask", {'flask'}), ("Tkinter", {'tkinter'})]),
    (230, 85, 38, [("PostgreSQL", {'postgresql'}), ("SQLite", {'sqlite'}), ("Docker", {'docker'}), ("JWT", {'jwt'})]),
    (330, 125, 56, [("Next.js", {'nextjs'}), ("TypeScript", {'typescript'}), ("React", {'react'}), ("Flutter", {'flutter'}), ("Tailwind", {'tailwindcss'})]),
]
have = {t.lower() for t in topics} | {k.lower() for k in lang_bytes}
cx, cy = 450, 195
b = T(40, 44, "Tech I actually use", 16, weight=700) + T(40, 66, "taken from the topics and languages of my public repos", 12, '#6f80b0')
for rx, ry, spd, items in RINGS:
    b += f"<ellipse cx='{cx}' cy='{cy}' rx='{rx}' ry='{ry}' fill='none' stroke='#25305a' stroke-dasharray='3 6'/>"
b += f"<circle cx='{cx}' cy='{cy}' r='38' fill='url(#ac)'/>" + T(cx, cy + 5, "Python", 15, '#1a1000', weight=800, anchor='middle')
for rx, ry, spd, items in RINGS:
    items = [it for it in items if it[1] & have]
    k = len(items)
    path = f"M{cx + rx},{cy} a{rx},{ry} 0 1,0 {-2 * rx},0 a{rx},{ry} 0 1,0 {2 * rx},0"
    for j, (lab, _) in enumerate(items):
        wp = len(lab) * 7.4 + 22
        b += (f"<g><animateMotion path='{path}' dur='{spd}s' begin='-{j * spd / k:.2f}s' repeatCount='indefinite'/>"
              f"<rect x='{-wp / 2:.1f}' y='-12' width='{wp:.1f}' height='24' rx='12' fill='#162049' stroke='#4da3ff' stroke-opacity='.6'/>"
              f"{T(0, 4, lab, 12, '#dbe4ff', anchor='middle')}</g>")
write('skills', card(900, 360, b))

# ---------- project cards (clickable in README) ----------
PROJ = [
    ("knowverse", "KNOWVERSE", "Turns long lesson videos into study notes", ["Next.js", "Node", "PostgreSQL"], '#ff9a3c', True),
    ("ReconX", "ReconX", "OSINT dashboard with PDF reports", ["Flask", "Python", "Shodan"], '#4da3ff', True),
    ("secureauth-api", "SecureAuth API", "JWT rotation, RBAC, rate limits", ["FastAPI", "PostgreSQL", "Docker"], '#c77dff', False),
    ("envguard", "envguard", "Catches env var drift and leaked secrets", ["Python", "CLI", "zero deps"], '#4dd6a0', False),
    ("samachar", "Samachar", "Hindi + English news app", ["Flutter", "Dart", "Provider"], '#ffd24d', True),
    ("password-manager", "Password Manager", "Fernet encrypted desktop vault", ["Python", "Tkinter", "Fernet"], '#ff6b8b', False),
]
byname = {r['name']: r for r in repos}
for i, (rn, title, desc, chips, col, live) in enumerate(PROJ):
    r = byname.get(rn)
    upd = ago(datetime.fromisoformat(r['pushed_at'].replace('Z', '+00:00'))) if r else ''
    b = (f"<rect x='1' y='1' width='438' height='198' rx='16' fill='#111936' stroke='{col}' stroke-opacity='.45'/>"
         f"<rect x='1' y='1' width='438' height='74' rx='16' fill='{col}' fill-opacity='.10'/>"
         f"<rect x='1' y='70' width='438' height='5' fill='{col}' fill-opacity='.10'/>"
         f"<rect x='24' y='20' width='44' height='44' rx='12' fill='{col}'/>"
         + T(46, 49, title[0], 22, '#1a1000', weight=800, anchor='middle'))
    b += T(82, 40, title, 20, weight=700)
    stat = ("LIVE" if live else "CODE ONLY")
    sw = 74 if live else 96
    b += (f"<rect x='{416 - sw}' y='24' width='{sw}' height='22' rx='11' fill='none' stroke='{'#27c93f' if live else col}' stroke-opacity='.8'/>"
          f"<circle cx='{416 - sw + 14}' cy='35' r='4' fill='{'#27c93f' if live else col}'>"
          + (f"<animate attributeName='opacity' values='1;.3;1' dur='1.8s' repeatCount='indefinite'/>" if live else '') + "</circle>"
          + T(416 - sw + 24, 39.5, stat, 11, '#27c93f' if live else col, weight=700))
    b += T(82, 62, "updated " + upd + (" · " + r['language'] if r and r.get('language') else ''), 11.5, '#6f80b0')
    b += T(24, 106, desc, 14, '#dbe4ff')
    x = 24
    for c in chips:
        w = len(c) * 7.2 + 22
        b += (f"<rect x='{x:.0f}' y='128' width='{w:.0f}' height='26' rx='13' fill='{col}' fill-opacity='.14' stroke='{col}' stroke-opacity='.5'/>"
              + T(x + w / 2, 145.5, c, 12, col, anchor='middle', family=MONO))
        x += w + 8
    b += f"<line x1='24' y1='172' x2='416' y2='172' stroke='#25305a'/>"
    b += T(24, 191, ("github.com/Cybersec-001/" + rn) if r else '', 11, '#6f80b0', family=MONO)
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' width='456' height='200' viewBox='-8 0 456 200'>{DEFS}"
           f"<g opacity='0'><animate attributeName='opacity' from='0' to='1' begin='{i * .15:.2f}s' dur='0.5s' fill='freeze'/>"
           f"<animateTransform attributeName='transform' type='translate' from='0 12' to='0 0' begin='{i * .15:.2f}s' dur='0.5s' fill='freeze'/>{b}</g></svg>")
    write(f'card-{i + 1}', svg)

def button(name, label, x, w, vbx, vbw, primary):
    if primary:
        body = (f"<rect x='{x}' y='1' width='{w}' height='38' rx='19' fill='url(#ac)'/>"
                + T(x + w / 2, 25, label, 14, '#1a1000', weight=700, anchor='middle'))
    else:
        body = (f"<rect x='{x}' y='1' width='{w}' height='38' rx='19' fill='#111936' stroke='#ff9a3c' stroke-opacity='.7'/>"
                + T(x + w / 2, 25, label, 14, '#ff9a3c', weight=700, anchor='middle'))
    write(name, f"<svg xmlns='http://www.w3.org/2000/svg' width='{vbw}' height='40' viewBox='{vbx} 0 {vbw} 40'>{DEFS}{body}</svg>")

button('btn-live', 'Live site ↗', 1, 214, -8, 228, True)
button('btn-code', 'Source code ↗', 225, 214, 220, 228, False)
button('btn-code-wide', 'Source code ↗', 1, 438, -8, 456, False)

print('ok', commits_total, longest, cs, latest['name'], [k for k, _ in top])
