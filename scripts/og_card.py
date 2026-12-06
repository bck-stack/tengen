"""1200x630 share card for tengen-go.vercel.app: the 1846 game after move 127, from p/kifu.

Usage: python scripts/og_card.py p/kifu/records.gno web/og.png <folder with inter-400.ttf and inter-700.ttf>
"""
import re
import sys

from PIL import Image, ImageDraw, ImageFont

records, out_path, font_dir = sys.argv[1], sys.argv[2], sys.argv[3]
src = open(records, encoding="utf-8").read()
line = next(l for l in src.splitlines() if '"ear-reddening-1846"' in l)
sgf = re.search(r'SGF: "(.*?)"\}', line).group(1).encode().decode("unicode_escape")
moves = re.findall(r";([BW])\[([a-s]{2})?\]", sgf)
N = 19
board = {}


def neighbors(p):
    x, y = p
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        q = (x + dx, y + dy)
        if 0 <= q[0] < N and 0 <= q[1] < N:
            yield q


def group(p):
    color, seen, stack, libs = board[p], {p}, [p], set()
    while stack:
        c = stack.pop()
        for q in neighbors(c):
            if q not in board:
                libs.add(q)
            elif board[q] == color and q not in seen:
                seen.add(q)
                stack.append(q)
    return seen, libs


captured = {"B": 0, "W": 0}
LAST = 127
for i, (color, xy) in enumerate(moves[:LAST], start=1):
    if not xy:
        continue
    p = (ord(xy[0]) - 97, ord(xy[1]) - 97)
    board[p] = color
    for q in list(neighbors(p)):
        if q in board and board[q] != color:
            g, libs = group(q)
            if not libs:
                for s in g:
                    del board[s]
                captured[color] += len(g)
last_xy = moves[LAST - 1][1]
last = (ord(last_xy[0]) - 97, ord(last_xy[1]) - 97)
assert moves[LAST - 1][0] == "B" and last_xy == "ji", (moves[LAST - 1], "move 127 should be Black K11 (ji)")

W, H = 1200, 630
img = Image.new("RGB", (W, H), "#111317")
d = ImageDraw.Draw(img)
bold = lambda s: ImageFont.truetype(f"{font_dir}/inter-700.ttf", s)  # noqa: E731
reg = lambda s: ImageFont.truetype(f"{font_dir}/inter-400.ttf", s)  # noqa: E731

# board on the right
bx, by, size = 620, 35, 560
d.rounded_rectangle((bx, by, bx + size, by + size), radius=14, fill="#d9a54a")
pad = 34
step = (size - 2 * pad) / (N - 1)
gx = lambda i: bx + pad + i * step  # noqa: E731
gy = lambda j: by + pad + j * step  # noqa: E731
for i in range(N):
    d.line((gx(i), gy(0), gx(i), gy(N - 1)), fill="#5a3d12", width=1)
    d.line((gx(0), gy(i), gx(N - 1), gy(i)), fill="#5a3d12", width=1)
for sx in (3, 9, 15):
    for sy in (3, 9, 15):
        d.ellipse((gx(sx) - 3.5, gy(sy) - 3.5, gx(sx) + 3.5, gy(sy) + 3.5), fill="#5a3d12")
r = step * 0.47
for (x, y), c in board.items():
    fill, edge = ("#111317", "#000000") if c == "B" else ("#f4f1ea", "#9a9384")
    d.ellipse((gx(x) - r, gy(y) - r, gx(x) + r, gy(y) + r), fill=fill, outline=edge)
lx, ly = gx(last[0]), gy(last[1])
d.ellipse((lx - r - 6, ly - r - 6, lx + r + 6, ly + r + 6), outline="#e8572f", width=4)

# text on the left
d.text((60, 70), "Tengen", font=bold(34), fill="#d9a54a")
d.text((60, 150), "Go, in Go,", font=bold(64), fill="#f4f1ea")
d.text((60, 225), "on Gno.", font=bold(64), fill="#d9a54a")
d.text((60, 318), "Every stone, capture, ko and rating", font=reg(26), fill="#c9c4b8")
d.text((60, 352), "is a Gno.land transaction.", font=reg(26), fill="#c9c4b8")
d.text((60, 386), "The chain is the referee.", font=reg(26), fill="#c9c4b8")
d.text((60, 448), "Shusaku vs Gennan Inseki, 1846, move 127:", font=reg(22), fill="#9a9384")
d.text((60, 478), "the ear-reddening move, replayed on chain.", font=reg(22), fill="#9a9384")
for _y, _t, _f in ((318, "Every stone, capture, ko and rating", reg(26)), (448, "Shusaku vs Gennan Inseki, 1846, move 127:", reg(22))):
    assert 60 + d.textlength(_t, font=_f) < bx - 20, _t
d.text((60, 545), "tengen-go.vercel.app", font=bold(26), fill="#f4f1ea")
img.save(out_path, optimize=True)
print("stones", len(board), "captured", captured, "move127", last_xy)
