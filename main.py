#!/usr/bin/env python3
"""news-image-20261126: a dense newspaper front page for Thursday 26 November 2026.

Stdlib only. Deterministic: no clock, no randomness, no network, no timestamps.
Draws a 1024x1024 8-bit grayscale PNG and writes it to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).
The page carries 50 dated story items across 9 regions, a timeline strip,
a by-the-numbers row, a Wednesday-night sport band and an audit footer.
"""
import os
import struct
import zlib

W, H = 1024, 1024

# 5x7 bitmap font, written for this entry. Glyphs are stored as one block:
# a line naming the character, then 7 rows of 5 cells ('#' on, '.' off),
# glyphs separated by blank lines. 'SPACE' names the blank glyph.
FONT_SRC = """
A
.###.
#...#
#...#
#####
#...#
#...#
#...#

B
####.
#...#
#...#
####.
#...#
#...#
####.

C
.####
#....
#....
#....
#....
#....
.####

D
####.
#...#
#...#
#...#
#...#
#...#
####.

E
#####
#....
#....
####.
#....
#....
#####

F
#####
#....
#....
####.
#....
#....
#....

G
.####
#....
#....
#.###
#...#
#...#
.###.

H
#...#
#...#
#...#
#####
#...#
#...#
#...#

I
.###.
..#..
..#..
..#..
..#..
..#..
.###.

J
..###
...#.
...#.
...#.
...#.
#..#.
.##..

K
#...#
#..#.
#.#..
##...
#.#..
#..#.
#...#

L
#....
#....
#....
#....
#....
#....
#####

M
#...#
##.##
#.#.#
#.#.#
#...#
#...#
#...#

N
#...#
##..#
#.#.#
#..##
#...#
#...#
#...#

O
.###.
#...#
#...#
#...#
#...#
#...#
.###.

P
####.
#...#
#...#
####.
#....
#....
#....

Q
.###.
#...#
#...#
#...#
#.#.#
#..#.
.##.#

R
####.
#...#
#...#
####.
#.#..
#..#.
#...#

S
.####
#....
#....
.###.
....#
....#
####.

T
#####
..#..
..#..
..#..
..#..
..#..
..#..

U
#...#
#...#
#...#
#...#
#...#
#...#
.###.

V
#...#
#...#
#...#
#...#
#...#
.#.#.
..#..

W
#...#
#...#
#...#
#.#.#
#.#.#
#.#.#
.#.#.

X
#...#
#...#
.#.#.
..#..
.#.#.
#...#
#...#

Y
#...#
#...#
.#.#.
..#..
..#..
..#..
..#..

Z
#####
....#
...#.
..#..
.#...
#....
#####

0
.###.
#...#
#..##
#.#.#
##..#
#...#
.###.

1
..#..
.##..
..#..
..#..
..#..
..#..
.###.

2
.###.
#...#
....#
...#.
..#..
.#...
#####

3
#####
...#.
..#..
...#.
....#
#...#
.###.

4
...#.
..##.
.#.#.
#..#.
#####
...#.
...#.

5
#####
#....
####.
....#
....#
#...#
.###.

6
..##.
.#...
#....
####.
#...#
#...#
.###.

7
#####
....#
...#.
..#..
.#...
.#...
.#...

8
.###.
#...#
#...#
.###.
#...#
#...#
.###.

9
.###.
#...#
#...#
.####
....#
...#.
.##..

SPACE
.....
.....
.....
.....
.....
.....
.....

.
.....
.....
.....
.....
.....
.##..
.##..

,
.....
.....
.....
.....
.##..
..#..
.#...

:
.....
.##..
.##..
.....
.##..
.##..
.....

;
.....
.##..
.##..
.....
.##..
..#..
.#...

!
..#..
..#..
..#..
..#..
..#..
.....
..#..

?
.###.
#...#
....#
...#.
..#..
.....
..#..

'
..#..
..#..
.#...
.....
.....
.....
.....

"
.#.#.
.#.#.
.....
.....
.....
.....
.....

-
.....
.....
.....
.###.
.....
.....
.....

(
...#.
..#..
.#...
.#...
.#...
..#..
...#.

)
.#...
..#..
...#.
...#.
...#.
..#..
.#...

/
....#
...#.
...#.
..#..
.#...
.#...
#....

&
.##..
#..#.
#.#..
.#...
#.#.#
#..#.
.##.#

%
##..#
##.#.
....#
...#.
..#..
#.#.#
#..##

$
..#..
.####
#.#..
.###.
..#.#
####.
..#..

#
.#.#.
.#.#.
#####
.#.#.
#####
.#.#.
.#.#.

@
.###.
#...#
#.###
#.#.#
#.##.
#....
.###.

+
.....
..#..
..#..
.###.
..#..
..#..
.....

=
.....
.....
#####
.....
#####
.....
.....

|
..#..
..#..
..#..
..#..
..#..
..#..
..#..

*
.....
.#.#.
..#..
.###.
..#..
.#.#.
.....
"""


def build_font(src):
    font = {}
    blocks = [b for b in src.strip().split("\n\n") if b.strip()]
    for block in blocks:
        lines = block.split("\n")
        name = lines[0].strip()
        rows = lines[1:8]
        if len(rows) != 7:
            raise ValueError("bad glyph block for %r" % name)
        key = " " if name == "SPACE" else name
        font[key] = rows
    return font


FONT = build_font(FONT_SRC)

WHITE, BLACK = 255, 0


def new_canvas():
    return bytearray([WHITE]) * (W * H)


def px(cv, x, y, v):
    if 0 <= x < W and 0 <= y < H:
        cv[y * W + x] = v


def rect(cv, x, y, w, h, v):
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            px(cv, xx, yy, v)


def hline(cv, x, y, w, v, t=1):
    rect(cv, x, y, w, t, v)


def vline(cv, x, y, h, v, t=1):
    rect(cv, x, y, t, h, v)


def circle(cv, cx, cy, r, v):
    # Midpoint circle outline.
    x, y, d = 0, r, 3 - 2 * r
    while x <= y:
        for dx, dy in ((x, y), (y, x), (-x, y), (-y, x),
                       (x, -y), (y, -x), (-x, -y), (-y, -x)):
            px(cv, cx + dx, cy + dy, v)
        if d < 0:
            d += 4 * x + 6
        else:
            d += 4 * (x - y) + 10
            y -= 1
        x += 1


def text_w(s, scale):
    return len(s) * 6 * scale


def draw_text(cv, x, y, s, scale, v):
    cx = x
    for ch in s:
        key = ch.upper() if ch.isalpha() else ch
        g = FONT.get(key, FONT["?"])
        for r in range(7):
            row = g[r]
            for c in range(5):
                if row[c] == "#":
                    rect(cv, cx + c * scale, y + r * scale, scale, scale, v)
        cx += 6 * scale
    return cx


def draw_centered(cv, x, y, w, s, scale, v):
    draw_text(cv, x + (w - text_w(s, scale)) // 2, y, s, scale, v)


def wrap(s, width):
    """Word-wrap s to lines of at most `width` characters."""
    lines, cur = [], ""
    for word in s.split(" "):
        if cur and len(cur) + 1 + len(word) > width:
            lines.append(cur)
            cur = word
        else:
            cur = cur + " " + word if cur else word
    if cur:
        lines.append(cur)
    return lines


def para(cv, x, y, s, scale, width, v, leading=None):
    """Draw a wrapped paragraph; return the number of lines drawn."""
    if leading is None:
        leading = 7 * scale + 4
    lines = wrap(s, width)
    for i, line in enumerate(lines):
        draw_text(cv, x, y + i * leading, line, scale, v)
    return len(lines)


def box(cv, x, y, w, h, v, t=2):
    hline(cv, x, y, w, v, t)
    hline(cv, x, y + h - t, w, v, t)
    vline(cv, x, y, h, v, t)
    vline(cv, x + w - t, y, h, v, t)


def write_png(cv, path):
    raw = b"".join(b"\x00" + bytes(cv[y * W:(y + 1) * W]) for y in range(H))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 0, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- stories
# (region tag, headline <= 26 chars, detail <= 104 chars = 2 lines at scale 1)
STORIES = [
    ("MIDDLE EAST", "CAIRO TANKER FIRE KILLS 31",
     "Fuel tanker crashes and burns on the ring road; about 25 hurt, health ministry says."),
    ("MIDDLE EAST", "HOUTHIS HIT SAUDI TARGETS",
     "Ports, a refinery and Riyadh's financial district hit; missiles intercepted over the capital."),
    ("EUROPE", "UKRAINE HITS AIRBASE",
     "Five planes damaged at Savasleyka; two Samara refineries hit as Kyiv takes missile fire."),
    ("ASIA", "KIM ORDERS NUCLEAR BUILDUP",
     "North Korea's leader orders wider deployment of tactical nuclear weapons, KCNA says."),
    ("ASIA", "FIRST PAKISTANI ASTRONAUT",
     "Muhammad Zeeshan Ali boards China's Tiangong station on the Shenzhou-24 mission."),
    ("MIDDLE EAST", "HAMAS SECURITY CHIEF DEAD",
     "Strikes on Shati camp kill the Hamas security chief, his wife and two daughters."),
    ("MIDDLE EAST", "GAZA FACES WINTER FLOODING",
     "1,000 displaced sites are at risk and 200,000 tents need replacing as winter closes in."),
    ("MIDDLE EAST", "NETANYAHU CHARGES IN DOUBT",
     "Judges recommend dropping the gravest charges in the prime minister's corruption trial."),
    ("MIDDLE EAST", "KNESSET ORDERS 7 OCT PROBE",
     "Parliament approves a commission to investigate the 7 October attacks."),
    ("EUROPE", "2,000 REACH CANARY ISLANDS",
     "About 2,000 migrants arrive in the Canary Islands in a single day."),
    ("AMERICAS", "MACY'S PARADE POSTPONED",
     "Thanksgiving parade moves to Saturday, a first, as a nor'easter bears down."),
    ("AMERICAS", "KING TIDES HIT CALIFORNIA",
     "High tides flood the coast as the storm system moves in."),
    ("MARKETS", "NASDAQ IN BEAR MARKET",
     "Index falls 20% from its peak, then recovers; Nvidia slides 3.9% to $149.30."),
    ("MARKETS", "ASIAN STOCKS RALLY",
     "Nikkei up 1.6%, Kospi 1.9%, Taiex 3.05% and Hang Seng 1.22%."),
    ("MARKETS", "OIL NEAR $95, GOLD $3,566",
     "Brent nears $95 and WTI about $84; Bitcoin near $60,636; US core PCE 3.3%."),
    ("EUROPE", "MURMANSK GOVERNOR SACKED",
     "Governor Chibis is detained on corruption charges, the Kremlin says."),
    ("EUROPE", "RUSSIA PASSES WAR BUDGET",
     "Lower house approves a 50-trillion-rouble military budget for 2027-29."),
    ("AMERICAS", "US CLEARS $621.9M FOR KYIV",
     "Washington clears a $621.9m package to support Ukraine's F-16 fighter jets."),
    ("EUROPE", "KYIV SEEKS FOUR-WAY TALKS",
     "Ukraine's president urges Ukraine-Russia-US-Europe talks as soon as possible."),
    ("AFRICA", "DRONE STRIKE KILLS TWO",
     "Two naval officers die after a Ukrainian drone strike on a Russian warship at Benghazi."),
    ("MIDDLE EAST", "TANKER HITS MINE IN HORMUZ",
     "An Iranian tanker strikes a mine in the strait; Tehran orders it closed 'further day by day'."),
    ("AMERICAS", "ALL OPTIONS OPEN ON IRAN",
     "Trump keeps 'all options on the table' on Iran, Kushner says, as a Gaza plan is outlined."),
    ("AMERICAS", "SANDERS: END AID TO ISRAEL",
     "Senator calls for an end to US military aid; Amnesty urges an ICC probe on births in Gaza."),
    ("AMERICAS", "BIRTHRIGHT ORDER BLOCKED",
     "A second judge blocks Trump's birthright-citizenship order."),
    ("AMERICAS", "NOROVIRUS HITS CRUISE SHIP",
     "268 fall ill aboard the Caribbean Princess, health officials say."),
    ("AMERICAS", "BARRETO WINS MISS UNIVERSE",
     "Jennifer Barreto is crowned Miss Universe 2026."),
    ("AFRICA", "CULT LEADER CONVICTED",
     "A Kenyan cult leader serving 200 years is convicted of new charges."),
    ("EUROPE", "TURKEY MARCHES FOR WOMEN",
     "Thousands protest violence against women across Turkey."),
    ("AFRICA", "SUDAN DRONE ATTACKS KILL 5",
     "Drone attacks kill five children in Khartoum and Omdurman."),
    ("EUROPE", "NATO: PREPARE FOR WAR",
     "NATO chief urges Europe to prepare for large-scale war; Poland asks NATO to down Russian missiles."),
]

# (day part, item <= 52 chars = 2 lines at scale 1 in a 158px column)
TIMELINE = [
    ("EARLY", "Nine more children reunited; total now 43."),
    ("MORNING", "NZ launches 6-month job-search visa."),
    ("MIDDAY", "Pacific 4.9C above normal; hail costs Victoria $50m."),
    ("AFTERNOON", "Ecuador: US talks focus on reviewing operations."),
    ("EVENING", "Japan data-centre boom faces resident revolt."),
    ("LATE", "Denny's restores Huang plaque; Vance: no pardon."),
]

# Wednesday-night football, reported Thursday morning.
SPORT = [
    "LIVERPOOL 3-0 CLUB BRUGGE (ISAK 2)",
    "BARCELONA 4-1 SABAH (GORDON 2)",
    "MAN UTD 2-2 SPORTING (FERNANDES 2)",
    "LILLE 2-1 BAYERN",
    "PSG 2-2 ROMA",
    "ATLETICO 2-0 VIKING",
    "INTER 2-0 STUTTGART",
    "FENERBAHCE 1-0 SHAKHTAR",
    "VILLARREAL 1-0 SLAVIA PRAGUE",
]

NUMBERS = [
    ("14", "NATIONS FACE NEW US TARIFFS"),
    ("31", "KILLED IN CAIRO TANKER FIRE"),
    ("500,000", "RUSSIAN DEAD, LEAK SHOWS"),
    ("200,000", "TENTS NEEDED IN FLOOD-HIT GAZA"),
]

TICKER_ITEMS = [
    "MERZ WARNS RUSSIA ESCALATING",
    "LEBANON TO OPEN 2ND AIRPORT",
    "SRI LANKA WAIVES ETA FOR INDIANS",
    "STATES URGE HALT TO RIOT-AGENT USE",
]

REGIONS = 9
TOTAL_ITEMS = 1 + len(STORIES) + len(TIMELINE) + len(SPORT) + len(TICKER_ITEMS)


def build_page():
    cv = new_canvas()
    M = 28                      # margin
    CW = W - 2 * M              # 968 content width
    x0, x1 = M, W - M

    # ---- masthead -------------------------------------------------------
    hline(cv, x0, 10, CW, BLACK, 3)
    # Small globe at the left of the masthead.
    circle(cv, 64, 48, 26, BLACK)
    hline(cv, 40, 48, 48, BLACK, 2)
    vline(cv, 64, 24, 48, BLACK, 2)
    circle(cv, 64, 48, 13, BLACK)
    draw_centered(cv, x0, 18, CW, "THE WORLD", 8, BLACK)
    draw_centered(cv, x0, 80, CW,
                  "THURSDAY 26 NOVEMBER 2026 - %d STORIES FROM %d REGIONS"
                  % (TOTAL_ITEMS, REGIONS), 2, BLACK)
    hline(cv, x0, 100, CW, BLACK, 3)
    hline(cv, x0, 105, CW, BLACK, 1)

    # ---- lead: tariffs ---------------------------------------------------
    draw_centered(cv, x0, 114, CW, "TARIFFS ON 14 NATIONS", 5, BLACK)
    draw_centered(cv, x0, 154, CW,
                  "US PROPOSES UP TO 25% ON CHINA, EU, JAPAN, INDIA", 3, BLACK)
    lead = ("Washington proposes tariffs of up to 25% on 14 trading partners, "
            "including China, the EU, Japan, India, South Korea, Vietnam and "
            "Taiwan. They would not stack on July's duties.")
    n_lead = para(cv, x0, 180, lead, 2, 80, BLACK)
    assert n_lead == 3, "lead wrapped to %d lines" % n_lead
    hline(cv, x0, 242, CW, BLACK, 2)

    # ---- timeline strip ---------------------------------------------------
    tl_y = 276
    colw, gap = 158, 4
    # Dotted rule with a dot per day-part.
    hline(cv, x0, 268, CW, BLACK, 1)
    for i, (part, text) in enumerate(TIMELINE):
        tx = x0 + i * (colw + gap)
        cx = tx + colw // 2
        rect(cv, cx - 3, 265, 7, 7, BLACK)
        draw_text(cv, tx, 250, part, 1, BLACK)
        n = para(cv, tx, tl_y, text, 1, 26, BLACK, leading=11)
        assert n <= 2, "timeline item wrapped to %d lines: %r" % (n, text)
    hline(cv, x0, 296, CW, BLACK, 2)

    # ---- around the world: 3-column story grid ---------------------------
    draw_text(cv, x0, 304, "AROUND THE WORLD", 2, BLACK)
    draw_text(cv, x1 - text_w("30 STORIES", 2), 304, "30 STORIES", 2, BLACK)
    gcolw, ggap = 312, 16
    cell_h = 51
    gy0 = 322
    for i, (tag, head, detail) in enumerate(STORIES):
        col = i % 3
        row = i // 3
        sx = x0 + col * (gcolw + ggap)
        sy = gy0 + row * cell_h
        if i % 3 == 0 and i:
            pass
        draw_text(cv, sx, sy, tag, 1, BLACK)
        hline(cv, sx, sy + 9, 40, BLACK, 1)
        assert len(head) <= 26, "headline too long: %r" % head
        draw_text(cv, sx, sy + 13, head, 2, BLACK)
        n = para(cv, sx, sy + 31, detail, 1, 52, BLACK, leading=11)
        assert n <= 2, "detail wrapped to %d lines: %r" % (n, detail)
    grid_end = gy0 + 10 * cell_h
    hline(cv, x0, grid_end + 8, CW, BLACK, 2)

    # ---- by the numbers ---------------------------------------------------
    ny = grid_end + 18
    draw_text(cv, x0, ny, "BY THE NUMBERS", 2, BLACK)
    bw2, bgap = 230, 16
    for i, (big, label) in enumerate(NUMBERS):
        bx2 = x0 + i * (bw2 + bgap)
        by2 = ny + 20
        box(cv, bx2, by2, bw2, 42, BLACK, 2)
        draw_centered(cv, bx2, by2 + 4, bw2, big, 3, BLACK)
        draw_centered(cv, bx2, by2 + 28, bw2, label, 1, BLACK)
    hline(cv, x0, ny + 66, CW, BLACK, 2)

    # ---- sport band -------------------------------------------------------
    sy0 = ny + 76
    draw_text(cv, x0, sy0, "SPORT - WEDNESDAY NIGHT", 2, BLACK)
    for i, result in enumerate(SPORT):
        col = i % 3
        row = i // 3
        sx = x0 + col * (gcolw + ggap)
        syy = sy0 + 18 + row * 11
        draw_text(cv, sx, syy, result, 1, BLACK)
    fy = sy0 + 18 + 3 * 11 + 6
    hline(cv, x0, fy, CW, BLACK, 2)

    # ---- footer ------------------------------------------------------------
    draw_centered(cv, x0, fy + 10, CW,
                  "%d STORIES - %d REGIONS - SOURCES: REUTERS / AP / AFP / BBC / "
                  "AL JAZEERA - DRAWN 26 NOV 2026" % (TOTAL_ITEMS, REGIONS),
                  1, BLACK)
    draw_centered(cv, x0, fy + 24, CW,
                  "ALSO: " + " - ".join(TICKER_ITEMS), 1, BLACK)
    assert fy + 24 + 7 <= H - 8, "footer overflows page"
    return cv


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    cv = build_page()
    n = write_png(cv, path)
    print("wrote %s (%d bytes)  stories=%d regions=%d"
          % (path, n, TOTAL_ITEMS, REGIONS))


if __name__ == "__main__":
    main()
