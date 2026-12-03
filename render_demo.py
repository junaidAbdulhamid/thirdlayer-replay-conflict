"""Optional editorial demo graphic; requires Pillow and Linux Lato fonts."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
report = json.loads((ROOT / "demo-result.json").read_text())
key = report["conflicts"][0]["key"]
actions = report["conflicts"][0]["actions"]
W, H = 1440, 1000
im = Image.new("RGB", (W, H), "#eff0e8")
d = ImageDraw.Draw(im)
dark, mute, red, navy = "#142828", "#48615c", "#983f3b", "#182e2d"
font_dir = Path("/usr/share/fonts/truetype/lato")
def txt(x, y, s, sz, style="Regular", color=dark):
    font = ImageFont.truetype(str(font_dir / f"Lato-{style}.ttf"), sz)
    d.text((x, y), s, fill=color, font=font, anchor="lt")
    assert d.textlength(s, font=font) < W - x - 55
def rule(y, color="#c4d0c6"):
    d.line((78, y, 1362, y), fill=color, width=2)
txt(78, 55, "PORTFOLIO PROTOTYPE   /   EVAL SUITE PREFLIGHT", 25, "Heavy", mute)
rule(111)
txt(78, 143, "Replay Conflict Preflight", 84, "Heavy")
txt(80, 253, "Same case. Same policy. Two approved actions.", 45, "Regular", mute)
d.rounded_rectangle((78, 354, 1362, 470), radius=14, fill=navy)
scope = key["scope"].replace("us", "US", 1)
label = f'{scope}   /   {key["case"]}   /   policy {key["policy_revision"]}'
txt(110, 397, label, 37, "Bold", "#f2f7ef")
txt(1175, 397, report["status"], 37, "Heavy", "#ffc9ae")
for x, action in zip((78, 738), ("accept_return", "route_to_review")):
    d.rounded_rectangle((x, 504, x+624, 766), radius=16, fill="#f9faf3", outline="#d1dacf", width=2)
    txt(x+30, 533, "APPROVED EXPECTATION", 23, "Heavy", mute)
    txt(x+30, 589, action.replace("_", " ").title(), 49, "Heavy")
    for i, row in enumerate(actions[action]):
        txt(x+30, 673+i*36, f'{row["id"].upper()}   ·   {row["reviewer"]}', 29, "Bold", mute)
rule(810)
txt(78, 847, f'{report["approved"]} approved fixtures   /   {report["groups_checked"]} groups checked   /   {report["conflict_count"]} conflict', 32, "Heavy")
txt(78, 921, "SYNTHETIC RETURNS DATA   /   NOT AN INTEGRATION", 24, "Heavy", red)
im.save(ROOT / "demo-preview.png", optimize=True)
