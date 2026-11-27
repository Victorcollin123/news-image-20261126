#!/usr/bin/env python3
"""THE WORLD -- Thursday 26 November 2026.

A newspaper front page summing up the world's news of Thursday
26 November 2026 in a single image: 64 dated stories across
10 regions, a day-in-brief timeline, a by-the-numbers row,
Wednesday night's football, and a ticker.

Standard library only. No network, no clock, no randomness:
two runs write byte-identical PNGs. Run with:

    MAKEFUN_OUTPUT_DIR=out python3 main.py

which writes out/entry.png (1024x1024, 8-bit grayscale).
"""

import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024
INK = 0
PAPER = 255

# ---------------------------------------------------------------- font
# A 5x7 bitmap font, drawn fresh for this entry. Each glyph is one
# 35-character string: 7 rows of 5 bits, top row first, '1' = ink.
# Only capitals, digits and punctuation are needed: all page text is
# set in capitals.

FONT = {
    "A": "01110100011000111111100011000110001",
    "B": "11110100011000111110100011000111110",
    "C": "01110100011000010000100001000101110",
    "D": "11110100011000110001100011000111110",
    "E": "11111100001000011110100001000011111",
    "F": "11111100001000011110100001000010000",
    "G": "01110100011000010111100011000101111",
    "H": "10001100011000111111100011000110001",
    "I": "01110001000010000100001000010001110",
    "J": "00111000100001000010000101001001100",
    "K": "10001100101010011000101001001010001",
    "L": "10000100001000010000100001000011111",
    "M": "10001110111010110101100011000110001",
    "N": "10001110011010110011100011000110001",
    "O": "01110100011000110001100011000101110",
    "P": "11110100011000111110100001000010000",
    "Q": "01110100011000110001101011001001101",
    "R": "11110100011000111110101001001010001",
    "S": "01111100001000001110000010000111110",
    "T": "11111001000010000100001000010000100",
    "U": "10001100011000110001100011000101110",
    "V": "10001100011000110001100010101000100",
    "W": "10001100011000110101101011101110001",
    "X": "10001100010101000100010101000110001",
    "Y": "10001100010101000100001000010000100",
    "Z": "11111000010001000100010001000011111",
    "0": "01110100011001110101110011000101110",
    "1": "00100011000010000100001000010001110",
    "2": "01110100010000100110010001000011111",
    "3": "11111000100010000010000011000101110",
    "4": "00010001100101010010111110001000010",
    "5": "11111100001111000001000011000101110",
    "6": "00110010001000011110100011000101110",
    "7": "11111000010001000100010000100001000",
    "8": "01110100011000101110100011000101110",
    "9": "01110100011000101111000010001001100",
    " ": "00000000000000000000000000000000000",
    ".": "00000000000000000000000000110001100",
    ",": "00000000000000000000011000010001000",
    ":": "00000011000110000000011000110000000",
    ";": "00000011000110000000011000010001000",
    "!": "00100001000010000100001000000000100",
    "?": "01110100010000100110001000000000100",
    "'": "00100001000100000000000000000000000",
    '"': "01010010100000000000000000000000000",
    "-": "00000000000000001110000000000000000",
    "(": "00010001000100001000010000010000010",
    ")": "01000001000001000010000100010001000",
    "/": "00001000100001000100010000100010000",
    "%": "11001110100001000100010000101110011",
    "$": "00100011111010001110001011111000100",
    "&": "01100100101010001000101011001001101",
    "+": "00000001000010001110001000010000000",
    "=": "00000000001111100000111110000000000",
    "*": "00000101010111011111011101010100000",
    "#": "01010010101111101010111110101001010",
    "@": "01110100011011110101101101000001110",
    "_": "00000000000000000000000000000011111",
    "[": "01110010000100001000010000100001110",
    "]": "01110000100001000010000100001001110",
    "<": "00010001000100010000010000010000010",
    ">": "01000001000001000001000100010001000",
    "^": "00100010101000100000000000000000000",
    "~": "00000000000100110110000000000000000",
    "|": "00100001000010000100001000010000100",
    "\\": "10000010000100000100000100001000001",
    "{": "00110010000100011110010000100000110",
    "}": "01100000100001001111000100001001100",
    "`": "01000001000000000000000000000000000",
    "£": "00110010000100011110010001000011110",
    "—": "00000000001111100000000000000000000",
    "–": "00000000000000001110000000000000000",
    "•": "00000011000110001100000000000000000",
    "×": "10001100010101000100010101000110001",
    "’": "00100001000100000000000000000000000",
}

BLANK = "00000000000000000000000000000000000"


def glyph(char):
    """Return the 35-bit pattern for a character, blank if unknown."""
    return FONT.get(char, BLANK)


# ---------------------------------------------------------------- page

class Page:
    """A 1024x1024 grayscale canvas, 255 = paper, 0 = ink."""

    def __init__(self):
        self.px = bytearray([PAPER]) * (WIDTH * HEIGHT)

    def set(self, x, y, value):
        if 0 <= x < WIDTH and 0 <= y < HEIGHT:
            self.px[y * WIDTH + x] = value

    def fill_rect(self, x, y, w, h, value):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(WIDTH, x + w)
        y1 = min(HEIGHT, y + h)
        for yy in range(y0, y1):
            base = yy * WIDTH
            for xx in range(x0, x1):
                self.px[base + xx] = value

    def hline(self, x, y, w, value=INK, thick=1):
        self.fill_rect(x, y, w, thick, value)

    def vline(self, x, y, h, value=INK, thick=1):
        self.fill_rect(x, y, thick, h, value)

    def circle(self, cx, cy, r, value=INK, thick=2):
        # Midpoint circle outline, plus a horizontal equator line.
        x = 0
        y = r
        d = 1 - r
        while x <= y:
            for dx, dy in ((x, y), (y, x), (-x, y), (-y, x),
                           (x, -y), (y, -x), (-x, -y), (-y, -x)):
                for t in range(thick):
                    self.set(cx + dx, cy + dy + t, value)
                    self.set(cx + dx + t, cy + dy, value)
            if d < 0:
                d += 2 * x + 3
            else:
                d += 2 * (x - y) + 5
                y -= 1
            x += 1
        self.hline(cx - r, cy, 2 * r + 1, value, thick)

    def text(self, x, y, s, scale=1, value=INK, bold=False):
        """Draw text left-aligned at (x, y). Returns the width drawn."""
        cx = x
        for ch in s:
            bits = glyph(ch)
            for row in range(7):
                for col in range(5):
                    if bits[row * 5 + col] == "1":
                        self.fill_rect(cx + col * scale, y + row * scale,
                                       scale, scale, value)
                        if bold:
                            self.fill_rect(cx + col * scale + 1,
                                           y + row * scale, scale, scale,
                                           value)
            cx += 6 * scale
        return cx - x

    def text_width(self, s, scale=1):
        return len(s) * 6 * scale

    def centred(self, y, s, scale=1, value=INK, bold=False):
        w = self.text_width(s, scale)
        self.text((WIDTH - w) // 2, y, s, scale, value, bold)

    def wrapped(self, x, y, s, max_chars, scale=1, value=INK,
                line_gap=2, max_lines=None):
        """Word-wrap text into lines of at most max_chars. Returns lines."""
        words = s.split(" ")
        lines = []
        cur = ""
        for word in words:
            trial = word if not cur else cur + " " + word
            if len(trial) <= max_chars:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        if max_lines is not None:
            lines = lines[:max_lines]
        yy = y
        for line in lines:
            self.text(x, yy, line, scale, value)
            yy += 7 * scale + line_gap
        return lines


def wrap_lines(s, max_chars, max_lines=None):
    """Word-wrap without drawing; used to size boxes before drawing."""
    words = s.split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if len(trial) <= max_chars:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    if max_lines is not None:
        lines = lines[:max_lines]
    return lines


# ---------------------------------------------------------------- png

def png_bytes(page):
    """Encode the page as a deterministic 8-bit grayscale PNG."""
    raw = bytearray()
    for y in range(HEIGHT):
        raw.append(0)  # filter: none
        raw += page.px[y * WIDTH:(y + 1) * WIDTH]
    compressed = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 0, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", compressed)
            + chunk(b"IEND", b""))


# ---------------------------------------------------------------- data
# Every item below is dated Thursday 26 November 2026 (Reuters / AP /
# AFP / BBC / Al Jazeera reporting of that day). Regions: Middle East,
# Europe, Asia, Africa, Americas, Markets, Oceania, Latin America,
# Sport, Tech -- 10 in all. Count: 1 lead + 40 grid + 8 timeline
# + 9 sport + 6 ticker = 64 stories.

LEAD_KICKER = "LEAD STORY -- WASHINGTON"
LEAD_HEAD = "US PROPOSES TARIFFS"
LEAD_HEAD_2 = "OF UP TO 25% ON 14 NATIONS"
LEAD_SUMMARY = [
    "THE WHITE HOUSE PUTS DUTIES OF UP TO 25% ON 14 TRADING PARTNERS,",
    "INCLUDING CHINA, THE EU, JAPAN, INDIA, SOUTH KOREA, VIETNAM AND",
    "TAIWAN. THE USTR SAYS THE NEW DUTIES WOULD NOT STACK ON JULY'S.",
]

# (region, headline) -- headlines kept to two lines at 38 chars a line.
GRID = [
    ("MIDDLE EAST", "CAIRO TANKER FIRE KILLS 31, 25 HURT ON RING ROAD"),
    ("MIDDLE EAST", "HOUTHIS HIT SAUDI PORTS, REFINERY AND RIYADH"),
    ("EUROPE", "UKRAINE STRIKES RUSSIAN AIRBASE, 5 PLANES DAMAGED"),
    ("ASIA", "KIM ORDERS WIDER NUCLEAR WEAPONS DEPLOYMENT"),
    ("ASIA", "FIRST PAKISTANI ASTRONAUT BOARDS TIANGONG"),
    ("MIDDLE EAST", "ISRAELI STRIKE KILLS HAMAS SECURITY CHIEF IN GAZA"),
    ("MIDDLE EAST", "GAZA'S DISPLACED FACE FLOODS; 200,000 TENTS NEEDED"),
    ("MIDDLE EAST", "JUDGES URGE DROPPING GRAVEST NETANYAHU CHARGES"),
    ("MIDDLE EAST", "KNESSET BACKS COMMISSION INTO 7 OCTOBER FAILURES"),
    ("EUROPE", "NEARLY 2,000 MIGRANTS REACH CANARY ISLANDS IN A DAY"),
    ("AMERICAS", "MACY'S PARADE POSTPONED AS NOR'EASTER HITS US EAST"),
    ("AMERICAS", "KING TIDES BATTER THE CALIFORNIA COAST"),
    ("MARKETS", "NASDAQ 100 BRIEFLY -20% FROM PEAK, THEN RECOVERS"),
    ("MARKETS", "ASIAN STOCKS RALLY; NIKKEI +1.6%, KOSPI +1.9%"),
    ("MARKETS", "BRENT NEAR $95, GOLD $3,566, BITCOIN $60,636"),
    ("EUROPE", "PUTIN FIRES MURMANSK GOVERNOR HELD ON GRAFT CHARGES"),
    ("EUROPE", "RUSSIA APPROVES 50-TRILLION-ROUBLE WAR BUDGET"),
    ("EUROPE", "US APPROVES $621.9M PACKAGE FOR UKRAINE F-16S"),
    ("EUROPE", "ZELENSKY URGES FOUR-WAY PEACE TALKS AT ONCE"),
    ("AFRICA", "TWO LIBYAN NAVAL OFFICERS DIE IN DRONE STRIKE"),
    ("MIDDLE EAST", "IRANIAN TANKER HITS MINE; STRAIT CLOSED FURTHER"),
    ("MIDDLE EAST", "KUSHNER: TRUMP KEEPS ALL OPTIONS OPEN ON IRAN"),
    ("AMERICAS", "SANDERS: END US MILITARY AID TO ISRAEL"),
    ("AMERICAS", "BIRTHRIGHT ORDER BLOCKED BY SECOND US JUDGE"),
    ("AMERICAS", "NOROVIRUS SICKENS 268 ABOARD CRUISE SHIP"),
    ("ASIA", "JENNIFER BARRETO WINS MISS UNIVERSE 2026"),
    ("AFRICA", "KENYAN CULT LEADER CONVICTED OF NEW CHARGES"),
    ("EUROPE", "TURKEY: THOUSANDS PROTEST VIOLENCE ON WOMEN"),
    ("AFRICA", "SUDAN DRONE STRIKES KILL FIVE CHILDREN"),
    ("EUROPE", "NATO CHIEF: EUROPE MUST PREPARE FOR LARGE WAR"),
    ("MIDDLE EAST", "IRANIAN DRONE STRIKE IN KUWAIT KILLS TWO ITALIANS"),
    ("EUROPE", "UK SIGNS £8BN DEAL TO UPGRADE NUCLEAR SUBMARINES"),
    ("ASIA", "BANGLADESH POLICE TEAR-GAS GARMENT WORKERS"),
    ("ASIA", "BANGKOK OIL PLANT BLAST INJURES NINE"),
    ("AFRICA", "DR CONGO UNREST DISRUPTS EBOLA RESPONSE"),
    ("EUROPE", "RUSSIA ATTACKS GRAIN SHIPS OFF ODESA"),
    ("ASIA", "JAPAN ORDERS CHINESE SHIPS FROM SENKAKU WATERS"),
    ("EUROPE", "ROMANIA CHARGES SIMION OVER ELECTION VIOLENCE"),
    ("EUROPE", "NORWAY BLAMES RUSSIAN HACKERS FOR DAM FAILURE"),
    ("AMERICAS", "US SLAPS SURPRISE TARIFFS ON BRAZIL IMPORTS"),
]

# (day part, item) -- two rows of four across the page.
TIMELINE = [
    ("OVERNIGHT", "MELANIA TRUMP: NINE MORE CHILDREN REUNITED, 43 IN ALL"),
    ("MORNING", "NEW ZEALAND OPENS 6-MONTH JOB-SEARCH VISA FOR GRADUATES"),
    ("MORNING", "EL NINO ALERT: PACIFIC +4.9C ABOVE NORMAL; HAIL WRECKS $50M OF CROPS"),
    ("MIDDAY", "ECUADOR: TALKS WITH US FOCUS ON REVIEWING OPERATIONS"),
    ("MIDDAY", "SPAIN'S DE COS NAMED NEXT ECB PRESIDENT"),
    ("AFTERNOON", "JAPAN DATA-CENTRE BOOM FACES RESIDENT REVOLT"),
    ("AFTERNOON", "FCC CLEARS SPACEX PLAN FOR 1M DATA-CENTRE SATELLITES"),
    ("EVENING", "DENNY'S RESTORES JENSEN HUANG PLAQUE; VANCE: NO PARDON NEEDED"),
]

# (big number, label)
NUMBERS = [
    ("14", "NATIONS FACE NEW US TARIFFS OF UP TO 25%"),
    ("31", "KILLED IN THE CAIRO RING-ROAD TANKER FIRE"),
    ("1,000,000", "SPACEX SATELLITES CLEARED BY THE FCC"),
    ("200,000", "TENTS NEEDED IN FLOOD-HIT GAZA"),
]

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

TICKER = [
    "MERZ WARNS RUSSIA IS ESCALATING ACROSS EUROPE",
    "LEBANON TO OPEN SECOND INTERNATIONAL AIRPORT NEXT MONTH",
    "SRI LANKA WAIVES ETA FOR INDIAN TRAVELLERS",
    "DOZENS OF STATES URGE RUSSIA TO HALT ALLEGED RIOT-AGENT USE",
    "WEST JAVA GOLD MINE COLLAPSE: NINE DEAD, 17 MISSING",
    "'EL CHAPO ISIDRO' TO FACE TRIAL IN MEXICO",
]


# ---------------------------------------------------------------- layout

MARGIN = 24
CONTENT_W = WIDTH - 2 * MARGIN  # 976
COL_W = CONTENT_W // 4          # 244


def draw_tag(page, x, y, label):
    """An inverted region tag: black box, white capitals."""
    w = len(label) * 6 + 8
    page.fill_rect(x, y, w, 11, INK)
    page.text(x + 4, y + 2, label, scale=1, value=PAPER)


def draw_section_head(page, y, label):
    page.text(MARGIN, y, label, scale=1, value=INK, bold=True)
    page.hline(MARGIN, y + 11, CONTENT_W, INK, 1)


def build_page():
    page = Page()

    # ---- masthead ------------------------------------------------
    page.circle(66, 48, 28, INK, 2)
    page.vline(66, 20, 57, INK, 2)
    page.centred(18, "THE WORLD", scale=5, bold=True)
    page.centred(60, "THURSDAY 26 NOVEMBER 2026", scale=2, bold=True)
    page.hline(MARGIN, 88, CONTENT_W, INK, 3)
    page.hline(MARGIN, 93, CONTENT_W, INK, 1)

    # ---- lead story ----------------------------------------------
    page.centred(102, LEAD_KICKER, scale=1, bold=True)
    page.centred(118, LEAD_HEAD, scale=3, bold=True)
    page.centred(142, LEAD_HEAD_2, scale=3, bold=True)
    yy = 170
    for line in LEAD_SUMMARY:
        page.centred(yy, line, scale=1)
        yy += 10
    page.hline(MARGIN, 206, CONTENT_W, INK, 2)

    # ---- timeline: the day in brief -------------------------------
    draw_section_head(page, 214, "THE DAY IN BRIEF")
    for i, (part, item) in enumerate(TIMELINE):
        col = i % 4
        row = i // 4
        x = MARGIN + col * COL_W
        y = 232 + row * 34
        draw_tag(page, x, y, part)
        page.wrapped(x, y + 14, item, 36, scale=1, max_lines=2)

    page.hline(MARGIN, 304, CONTENT_W, INK, 1)

    # ---- grid: 40 stories ----------------------------------------
    draw_section_head(page, 312, "WORLD -- 40 STORIES")
    for i, (region, headline) in enumerate(GRID):
        col = i % 4
        row = i // 4
        x = MARGIN + col * COL_W
        y = 330 + row * 44
        draw_tag(page, x, y, region)
        page.wrapped(x, y + 14, headline, 38, scale=1, max_lines=2)

    # ---- by the numbers -------------------------------------------
    y0 = 778
    for i, (big, label) in enumerate(NUMBERS):
        x = MARGIN + i * COL_W
        page.fill_rect(x, y0, COL_W - 6, 62, PAPER)
        page.vline(x, y0, 62, INK, 1)
        page.vline(x + COL_W - 6, y0, 62, INK, 1)
        page.hline(x, y0, COL_W - 6, INK, 1)
        page.hline(x, y0 + 62, COL_W - 6, INK, 1)
        bw = page.text_width(big, scale=3)
        page.text(x + (COL_W - 6 - bw) // 2, y0 + 6, big, scale=3,
                  bold=True)
        lines = wrap_lines(label, 34, max_lines=2)
        ly = y0 + 32
        for line in lines:
            lw = page.text_width(line, scale=1)
            page.text(x + (COL_W - 6 - lw) // 2, ly, line, scale=1)
            ly += 9

    # ---- sport -----------------------------------------------------
    draw_section_head(page, 852, "SPORT -- WEDNESDAY NIGHT")
    for i, result in enumerate(SPORT):
        col = i % 3
        row = i // 3
        x = MARGIN + col * (CONTENT_W // 3)
        y = 870 + row * 13
        page.text(x, y, result, scale=1)

    # ---- ticker ----------------------------------------------------
    draw_section_head(page, 914, "ALSO IN THE WORLD")
    page.text(MARGIN, 932,
              " • ".join(TICKER[:3]), scale=1)
    page.text(MARGIN, 944,
              " • ".join(TICKER[3:]), scale=1)

    # ---- footer ----------------------------------------------------
    page.hline(MARGIN, 962, CONTENT_W, INK, 2)
    page.centred(972,
                 "SOURCES: REUTERS / AP / AFP / BBC / AL JAZEERA -- "
                 "ALL 64 STORIES DATED THURSDAY 26 NOVEMBER 2026",
                 scale=1)
    page.centred(984,
                 "64 STORIES ACROSS 10 REGIONS -- DETERMINISTIC RENDER "
                 "-- NO NETWORK -- TWO RUNS BYTE-IDENTICAL",
                 scale=1)
    return page


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    data = png_bytes(build_page())
    path = os.path.join(outdir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
