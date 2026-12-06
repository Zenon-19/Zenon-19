#!/usr/bin/env python3
"""Reads your pinned GitHub repos and turns them into animated SVG cards + a README block."""
import json, os, re, sys, textwrap, urllib.request
from html import escape

USER   = os.environ.get("GH_USER") or os.environ.get("GITHUB_REPOSITORY_OWNER") or "Zenon-19"
TOKEN  = os.environ.get("GITHUB_TOKEN", "")
README = os.environ.get("README_PATH", "README.md")
OUTDIR = os.environ.get("PIN_DIR", "assets/pinned")
FIXTURE = os.environ.get("PINNED_FIXTURE")

QUERY = """query($login:String!){user(login:$login){pinnedItems(first:6,types:REPOSITORY){nodes{
... on Repository{name description url stargazerCount forkCount primaryLanguage{name color}
repositoryTopics(first:3){nodes{topic{name}}}}}}}}"""

CY, PK, PU, GRY = "#00E5FF", "#FF4D8D", "#A855F7", "#7d8aa6"
MONO = "font-family=\"'Courier New',Consolas,monospace\""
SANS = "font-family=\"'Segoe UI','Helvetica Neue',Arial,sans-serif\""

def fetch():
    if FIXTURE:
        return json.load(open(FIXTURE, encoding="utf-8"))
    if not TOKEN:
        sys.exit("GITHUB_TOKEN is missing")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json", "User-Agent": "pinned-updater"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        sys.exit(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]["pinnedItems"]["nodes"]

def asm(content, dx, dy, start, dur=14, build=1.0, hold=11.0):
    kt = f"0;{start/dur:.4f};{(start+build)/dur:.4f};{hold/dur:.4f};1"
    sp = "0 0 1 1;0.15 0.85 0.25 1;0 0 1 1;0.6 0 0.9 0.3"
    return (f'<g opacity="0"><animateTransform attributeName="transform" type="translate" '
            f'values="{dx},{dy};{dx},{dy};0,0;0,0;{dx},{dy}" keyTimes="{kt}" calcMode="spline" keySplines="{sp}" dur="{dur}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;0;1;1;0" keyTimes="{kt}" calcMode="spline" keySplines="{sp}" dur="{dur}s" repeatCount="indefinite"/>{content}</g>')

def brackets(x, y, w, h, c, l=18, sw=3):
    return f'<path d="M{x} {y+l}V{y}H{x+l}M{x+w-l} {y}H{x+w}V{y+l}M{x+w} {y+h-l}V{y+h}H{x+w-l}M{x+l} {y+h}H{x}V{y+h-l}" fill="none" stroke="{c}" stroke-width="{sw}"/>'

def card(i, n):
    W, H = 580, 258
    name = escape(n["name"])
    desc = (n.get("description") or "No description yet — add one in the repo settings.").strip()
    wrapped = textwrap.wrap(desc, width=56)
    lines = wrapped[:3]
    if len(wrapped) > 3:
        lines[-1] = lines[-1][:53].rstrip() + "…"
    lang = n.get("primaryLanguage") or {}
    lname = escape(lang.get("name") or "—"); lcol = lang.get("color") or GRY
    topics = [t["topic"]["name"] for t in (n.get("repositoryTopics") or {}).get("nodes", [])][:3]
    stars, forks = n.get("stargazerCount", 0), n.get("forkCount", 0)
    tag = f'PIN {i:02d} // {lname.upper() if lname != "—" else "REPOSITORY"}'
    parts = []
    parts.append(asm(f'<circle cx="34" cy="36" r="4" fill="{PK}"/><text x="46" y="40" {MONO} font-size="12" letter-spacing="1.5" fill="{PK}">{tag}</text>', -60, 0, 0.3))
    parts.append(asm(f'<text x="552" y="40" text-anchor="end" {MONO} font-size="12" letter-spacing="1" fill="{CY}">↗ OPEN</text>', 60, 0, 0.4))
    parts.append(asm(f'<text x="28" y="86" {SANS} font-size="26" font-weight="700" fill="#fff">{name}</text>'
                     f'<rect x="28" y="98" width="70" height="4" fill="{CY}"/><rect x="106" y="98" width="26" height="4" fill="{PK}"/>', -80, 0, 0.6))
    for k, ln in enumerate(lines):
        parts.append(asm(f'<text x="28" y="{134+k*22}" {SANS} font-size="14.5" fill="#b7c3d9">{escape(ln)}</text>', 90 if k % 2 == 0 else -90, 0, 0.9 + k * 0.25))
    cx = 28; chips = ""
    for t in topics:
        wd = len(t) * 7 + 18
        chips += f'<rect x="{cx}" y="196" width="{wd}" height="22" rx="11" fill="#10192c" stroke="#1e3a5f"/><text x="{cx+wd/2}" y="211" text-anchor="middle" {MONO} font-size="11" fill="{PU}">{escape(t)}</text>'
        cx += wd + 8
    if chips:
        parts.append(asm(chips, 0, 40, 1.6))
    foot = (f'<circle cx="34" cy="238" r="5" fill="{lcol}"/><text x="46" y="242" {MONO} font-size="12" fill="{GRY}">{lname}</text>'
            f'<text x="190" y="242" {MONO} font-size="12" fill="{GRY}">★ {stars}</text><text x="260" y="242" {MONO} font-size="12" fill="{GRY}">FORKS {forks}</text>')
    parts.append(asm(foot, 0, 40, 1.9))
    corners = (asm(brackets(4, 4, W-8, H-8, CY, 20, 3), 0, 0, 0.0, build=0.8))
    body = "\n".join(parts)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<rect x="2" y="2" width="{W-4}" height="{H-4}" rx="12" fill="#080d1a" stroke="#1e3a5f"/>{corners}\n{body}</svg>')

def main():
    nodes = [n for n in fetch() if n]
    os.makedirs(OUTDIR, exist_ok=True)
    for f in os.listdir(OUTDIR):
        if f.startswith("pin-") and f.endswith(".svg"):
            os.remove(os.path.join(OUTDIR, f))
    if not nodes:
        nodes = [{"name": "no-pinned-repos-yet", "description": "Pin up to 6 repositories on your GitHub profile and they will appear here automatically."}]
    html = []
    for i, n in enumerate(nodes, 1):
        path = os.path.join(OUTDIR, f"pin-{i}.svg")
        open(path, "w", encoding="utf-8").write(card(i, n))
        url = n.get("url") or f"https://github.com/{USER}"
        html.append(f'<a href="{url}"><img src="./{path.replace(os.sep, "/")}" alt="{escape(n["name"])}" width="49%" /></a>')
    block = "<!--PINNED:START-->\n<p align=\"center\">\n  " + "\n  ".join(html) + "\n</p>\n<!--PINNED:END-->"
    text = open(README, encoding="utf-8").read()
    new, c = re.subn(r"<!--PINNED:START-->.*?<!--PINNED:END-->", lambda m: block, text, flags=re.S)
    if c == 0:
        sys.exit("Markers <!--PINNED:START--> / <!--PINNED:END--> not found in README")
    open(README, "w", encoding="utf-8").write(new)
    print(f"Updated {len(nodes)} pinned card(s)")

if __name__ == "__main__":
    main()
