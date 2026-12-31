"""Render a standalone SVG from the A3 summary and paired outcomes."""
import csv
from experiments.archive_memory.CompareBudgets import DEST, CAPS


def chart():
    with (DEST/"summary.csv").open(encoding="utf-8-sig") as f:
        rows = {(r["group"], int(r["cap"])):r for r in csv.DictReader(f)}
    xs = [84 + 520*(c-1200)/4800 for c in CAPS]
    pieces = ['<svg xmlns="http://www.w3.org/2000/svg" width="980" height="440" viewBox="0 0 980 440" role="img">',
              '<title>Paired retrieval on LoCoMo by context limit</title>',
              '<rect width="100%" height="100%" rx="16" fill="#f7f9fc"/>',
              '<g font-family="Segoe UI,Arial,sans-serif" font-size="15" fill="#173048">',
              '<text x="30" y="40" font-size="23" font-weight="700">What more context buys</text>',
              '<text x="30" y="67">Same 200 questions and frozen retrieval rankings at each limit</text>']
    for tick in range(0, 101, 20):
        y = 344 - 2.4*tick
        pieces.append(f'<path d="M84 {y} H604" stroke="#d9e1e9"/><text x="73" y="{y+5}" text-anchor="end">{tick}%</text>')
    for x,cap in zip(xs, CAPS):
        pieces.append(f'<text x="{x}" y="370" text-anchor="middle">{cap:,}</text>')
    pieces.append('<text x="344" y="406" text-anchor="middle">Reader context limit (tokens)</text>')
    for i,(label,group,field,den,color) in enumerate([
        ("Answer accuracy", "all","correct","n","#155fa0"),
        ("All cited turns found", "all","complete","annotated","#01765d"),
        ("Multi-source coverage", "multi_source","complete","annotated","#ad4c19")]):
        values = [100*int(rows[group,c][field])/int(rows[group,c][den]) for c in CAPS]
        points = list(zip(xs,[344 - 2.4*v for v in values]))
        coords = " ".join(f"{x},{y}" for x,y in points)
        pieces.append(f'<polyline fill="none" stroke="{color}" stroke-width="3" points="{coords}"/>')
        for x,y in points:
            pieces.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{color}" stroke="#fff"/>')
        pieces.append(f'<text x="672" y="{123+i*81}" font-weight="700" fill="{color}">{label} (n={rows[group,CAPS[0]][den]})</text>')
        pieces.append(f'<text x="672" y="{150+i*81}" font-size="18">' + "  /  ".join(f"{v:.1f}%" for v in values) + "</text>")
    pieces.append('<text x="672" y="368" font-size="13">Values follow increasing token limits.</text></g></svg>')
    (DEST/"curve.svg").write_text("\n".join(pieces), encoding="utf8")


if __name__ == "__main__":
    chart()
