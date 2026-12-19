"""Draw the six reusable Night Shift landscapes as self-contained SVG fragments."""

from math import cos, pi, sin
from random import Random

MOTION = """<style>
    @media (prefers-reduced-motion: no-preference) {
      @keyframes glint { 0%,100% {opacity:.35} 50% {opacity:1} }
      @keyframes transmit { to {stroke-dashoffset:-70} }
      @keyframes sweep { 0%,100% {transform:rotate(-8deg);opacity:.6} 50% {transform:rotate(9deg);opacity:1} }
      @keyframes ripple { from {transform:translateX(-4px);opacity:.54} to {transform:translateX(5px);opacity:.94} }
      @keyframes signal { from {stroke-dashoffset:24;opacity:.96} to {stroke-dashoffset:-360;opacity:.96} }
      @keyframes turn { to {transform:rotate(360deg)} }
      @keyframes cross { 0% {transform:translateX(165px);opacity:0} 20%,84% {opacity:1} 100% {transform:translateX(440px);opacity:0} }
      @keyframes lights { 0%,23%,100% {opacity:1} 45%,73% {opacity:.08} }
      .star {animation:glint 4s ease-in-out infinite}
      .radio {animation:transmit 4s linear infinite}
      .beam {transform-origin:312px 78px;animation:sweep 8s ease-in-out infinite}
      .water {animation:ripple 2s ease-in-out infinite alternate}
      .signal {animation:signal 4s linear infinite}
      .hand {transform-origin:249px 111px;animation:turn 24s linear infinite}
      .car {animation:cross 8s linear infinite}
      .lit {animation:lights 8s ease-in-out infinite}
    }
    </style>"""


def scene(n):
    # A fixed seed keeps the landscape identical across sizes and refreshes.
    rng = Random(59 + n)
    rand = rng.uniform
    out = []
    emit = out.append
    sky, glow, hot, distant, mid, front, dark = [
        (
            ["#191933", "#5e345f", "#d85f61", "#ffae66", "#ffdc9a"],
            "#ff9241",
            "#fff2b5",
            "#b7575b",
            "#77334c",
            "#381e3a",
            "#150f22",
        ),
        (
            ["#090f2d", "#123766", "#206984", "#62c9c2", "#ddf5db"],
            "#6bfce0",
            "#f2ffe7",
            "#35788a",
            "#16405c",
            "#0d243e",
            "#070f21",
        ),
        (
            ["#100f38", "#362873", "#724baf", "#dc7fa6", "#ffb387"],
            "#eb82ff",
            "#fff2df",
            "#9b639f",
            "#513977",
            "#271e52",
            "#100e26",
        ),
        (
            ["#151431", "#563862", "#b84e73", "#fa8772", "#ffbd92"],
            "#ff7185",
            "#ffecb5",
            "#a85176",
            "#5f3058",
            "#391d3c",
            "#140f26",
        ),
        (
            ["#0a1933", "#104660", "#258774", "#a4d989", "#fce492"],
            "#7affce",
            "#fcffd9",
            "#418886",
            "#1f535f",
            "#113046",
            "#081525",
        ),
        (
            ["#171a38", "#443a68", "#985a61", "#ec9d47", "#ffe2a4"],
            "#ffa747",
            "#ffefb9",
            "#945560",
            "#62334c",
            "#362343",
            "#161227",
        ),
    ][n]

    def grad(name, colors, attrs='x2="0" y2="1"'):
        emit(
            f'<linearGradient id="{name}" {attrs}>'
            + "".join(
                f'<stop offset="{i / (len(colors) - 1):.2f}" stop-color="{c}"/>'
                for i, c in enumerate(colors)
            )
            + "</linearGradient>"
        )

    def path(d, c, opacity=1, more=""):
        emit(f'<path fill="{c}" d="{d}" opacity="{opacity}" {more}/>')

    def line(d, c, w=1, a=1, more=""):
        path(d, "none", a, f'stroke="{c}" stroke-width="{w}" {more}')

    def dot(x, y, r, c, a=1):
        emit(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{c}" opacity="{a}"/>')

    def points(arr):
        return " ".join(f"{x:.1f},{y:.1f}" for x, y in arr)

    def flare(x, y, r, bright=True):
        dot(x, y, r, "url(#halo)")
        if bright:
            dot(x, y, 1.75, hot)

    def edge(knots, rough):
        def segment(x, y, X, Y):
            if X - x < 4:
                return [(x, y)]
            u, v = (x + X) / 2, (y + Y) / 2 + rand(-1, 1) * rough * (X - x) ** 0.61
            return segment(x, y, u, v) + segment(u, v, X, Y)

        return sum([segment(*p, *q) for p, q in zip(knots, knots[1:])], []) + [knots[-1]]

    def ridge(knots, c, rough=0.7, trees=0):
        arr = edge(knots, rough)
        path("M" + points(arr) + "V235H-50Z", c)
        if trees:
            branches = []
            for x, y in arr:
                h = rand(0.14, 1) * trees
                w = h * rand(0.14, 0.25)
                branches.append(f"M{x:.1f} {y - h:.1f}l{w:.1f} {h + 3:.1f}h{-2 * w:.1f}z")
            path("".join(branches), c)
        return arr

    def pine(x, y, h, c):
        branches = [f"M{x - 0.012 * h:.1f} {y}v{-h * 0.8:.1f}h{0.024 * h:.1f}V{y}Z"]
        for side in [-1, 1]:
            pts = [(x, y - h)]
            for i in range(1, 18):
                k = i / 19
                b = h * side * (0.02 + k * 0.19) * rand(0.54, 1)
                t = y - h + h * k
                pts.extend(
                    [
                        (x + b * 0.36, t - h * 0.063),
                        (x + b, t),
                        (x + b * 0.72, t - h * 0.007),
                        (x + b * 0.81, t + h * 0.023),
                        (x + b * 0.26, t - h * 0.012),
                    ]
                )
            pts.append((x, y - 2))
            branches.append("M" + points(pts) + "Z")
        path("".join(branches), c)

    emit("<defs>")
    grad("sky", sky)
    grad("lake", [mid, front, dark])
    grad("sun", [hot, "#ffbd52"])
    emit(
        f'<radialGradient id="halo"><stop stop-color="{glow}"/><stop offset=".3" stop-color="{glow}" stop-opacity=".4"/><stop offset="1" stop-color="{glow}" stop-opacity="0"/></radialGradient></defs>'
    )
    path("M-20 0H500V229H-20Z", "url(#sky)")
    for _ in range(115):
        x, y = rand(0, 430), rand(1, 109)
        dot(x, y, round(rand(0.3, 1.05), 1), hot, round(rand(0.25, 0.95), 2))
    for x, y in [(110, 52), (227, 24), (350, 62), (152, 88), (374, 52)]:
        emit(f'<g class="star" style="animation-delay:-{x % 13 / 3:.2f}s">')
        line(f"M{x - 3} {y}h6m-3 -4v8", hot, 0.8, 0.8)
        flare(x, y, 6, False)
        emit("</g>")
    if n == 0:
        flare(287, 99, 126, False)
        dot(287, 99, 40, "url(#sun)")
        for i in range(5):
            line(f"M246 {105 + i * 6}h82", "#fc9156", 1 + i * 0.68, 0.72)
    if n == 1:
        flare(226, 58, 68, False)
        path("M233 34a24 24 0 1 0 16 34A22 22 0 0 1 233 34Z", hot)
        for x, y in [(190, 81), (213, 93), (182, 97)]:
            path(f"M{x} {y}q4 -1 6 2q2 -5 8 -5q-6 2 -8 7Z", dark)
    if n == 2:
        for x, y in [(142, 50), (204, 38), (353, 23), (381, 71)]:
            line(f"M{x} {y}l42 -21", hot, 0.7, 0.46)
            dot(x, y, 1.25, hot)
        dot(316, 105, 55, "url(#halo)", 0.58)
    for i in range(27):
        x, y, w = rand(0, 435), rand(60, 131), rand(12, 98)
        path(
            f"M{x:.1f} {y:.1f}l{w * 0.72:.1f} {-rand(0.8, 4):.1f}l{w * 0.28:.1f} 1Z",
            hot,
            round(rand(0.06, 0.25), 2),
        )
    if n == 0:
        ridge(
            [
                (0, 98),
                (122, 123),
                (160, 103),
                (195, 117),
                (265, 135),
                (347, 98),
                (380, 117),
                (430, 84),
            ],
            distant,
            1.2,
        )
        ridge([(0, 131), (190, 146), (243, 159), (328, 124), (380, 139), (430, 120)], mid, 1)
        ridge(
            [(0, 138), (179, 167), (230, 192), (315, 161), (372, 157), (430, 122)], front, 0.52, 9
        )

        def tower(x, y, h):
            emit(f'<g transform="translate({x} {y}) scale({h / 70:.2f})">')
            line(
                "M-12 2L0 -66 12 2M-10 -10L7 -25 -5 -39 3 -51 -2 -57M10 -10L-7 -25 5 -39 -3 -51 2 -57M0 -70V0",
                dark,
                2,
            )
            line("M-9 -24H9M-6 -42H6M-8 -55H8", dark, 2.5)
            for i in [-1, 1]:
                line(f"M{i * 8} -61v9", dark, 3)
                for j in [11, 16]:
                    line(f"M{i * j} -78q{i * 5} 8 0 16", hot, 1.25, 0.8)
            emit('<g class="star">')
            flare(0, -70, 17)
            emit("</g>")
            emit("</g>")

        line(
            "M102 115Q151 32 201 62Q295 18 365 106",
            hot,
            1,
            0.85,
            'class="radio" stroke-dasharray="3 4"',
        )
        line(
            "M201 62Q295 18 365 106",
            hot,
            3,
            0,
            'class="signal" stroke-linecap="round" stroke-dasharray="16 176" pathLength="192"',
        )
        tower(102, 154, 39)
        tower(365, 147, 41)
        tower(201, 141, 79)
        ridge(
            [
                (0, 124),
                (103, 152),
                (139, 158),
                (197, 138),
                (216, 140),
                (295, 195),
                (370, 201),
                (430, 176),
            ],
            dark,
            0.53,
            6,
        )
        for x, y, h in [
            (158, 158, 22),
            (175, 146, 16),
            (227, 155, 21),
            (248, 175, 34),
            (366, 221, 42),
            (390, 209, 70),
            (415, 209, 98),
        ]:
            pine(x, y, h, dark)
    elif n == 1:
        ridge(
            [(0, 111), (75, 101), (161, 134), (215, 151), (295, 133), (347, 141), (430, 97)],
            distant,
            1.02,
        )
        ridge(
            [(0, 146), (102, 128), (157, 141), (184, 152), (232, 159), (325, 152), (430, 126)],
            mid,
            0.54,
            5,
        )
        path("M0 155H440V227H0Z", "url(#lake)")
        for i in range(190):
            x, y = rand(40, 434), rand(156, 221)
            line(f"M{x:.1f} {y:.1f}h{rand(1, 21):.1f}", glow, 0.8, round(rand(0.05, 0.36), 2))
        emit('<g class="water">')
        for x in (225, 310):
            for i in range(38):
                y = rand(156, 215)
                dx = (y - 148) * 0.39
                line(
                    f"M{x + rand(-dx, dx) - 4:.1f} {y:.1f}h{rand(2, 15):.1f}",
                    hot,
                    1,
                    round(rand(0.2, 0.85), 2),
                )
        emit('</g><g class="beam">')
        path("M312 78L128 88 118 120Z", hot, 0.33)
        path("M312 78L446 86 446 104Z", hot, 0.24)
        emit("</g>")
        path("M297 145L304 90H320L327 145Z", dark)
        path("M299 91H324L320 86H304ZM301 72L312 63L323 72Z", dark)
        path("M305 73H319V85H305Z", hot)
        line("M304 72V86M320 72V86M312 67V58M299 85H325M299 81V89M325 81V89", dark, 2)
        path("M304 104h3v6h-3zM303 122h3v6h-3zM277 143v-14l11-8 11 8v15Z", dark)
        path("M282 133h4v5h-4zM289 133h4v5h-4z", hot)
        flare(312, 78, 36)
        path("M302 99l-4 40 3-2 4-38Z", glow, 0.45)
        path(
            "M236 172L260 161 273 150 280 143 300 139 322 135 342 127 363 130 425 93V173L398 171 386 175 368 169 355 169 333 165 312 167 289 164Z",
            dark,
        )
        for i in range(90):
            x, y = rand(0, 430), rand(175, 220)
            line(f"M{x:.1f} {y:.1f}h{rand(3, 26):.1f}", glow, 0.9, round(rand(0.05, 0.23), 2))
        for x, y, h in [
            (341, 135, 32),
            (352, 141, 44),
            (370, 131, 52),
            (389, 122, 70),
            (400, 130, 64),
            (420, 120, 91),
        ]:
            pine(x, y, h, dark)
        ridge(
            [(0, 138), (120, 161), (176, 192), (238, 225), (310, 222), (386, 179), (440, 162)],
            dark,
            0.45,
            5,
        )
    elif n == 2:
        peaks = [
            (0, 91),
            (146, 122),
            (192, 98),
            (222, 133),
            (286, 68),
            (341, 130),
            (384, 91),
            (431, 118),
        ]
        ridge(peaks, distant, 1.4)
        ridge(
            [
                (0, 153),
                (121, 122),
                (151, 134),
                (202, 94),
                (219, 108),
                (236, 101),
                (285, 57),
                (336, 118),
                (350, 107),
                (370, 129),
                (419, 102),
            ],
            mid,
            0.88,
        )
        path(
            "M220 120L285 57 275 81 261 88 255 106 256 93 244 99 240 109 233 106Z M285 57L313 92 297 83 302 97 291 81Z M169 121L202 94 191 112 188 107Z",
            "#ffbad0",
            0.86,
        )
        path("M286 59L269 105 283 95 272 125 316 142 310 112 298 94Z", front, 0.64)
        ridge(
            [(0, 117), (166, 177), (244, 149), (282, 165), (340, 138), (434, 124)], front, 0.84, 7
        )
        for x, y in [(147, 118), (258, 144), (360, 105)]:
            path(f"M{x - 10} {y + 42}l4 -34h12l4 34Z", dark)
            line(f"M{x} {y - 4}v32m-8 -21h16", dark, 3)
        line(
            "M147 118L221 48 258 144 360 105 322 33 221 48M147 118L258 144M221 48L360 105",
            hot,
            1.15,
            0.86,
        )
        line(
            "M221 48L322 33 360 105 258 144Z",
            hot,
            2.8,
            0,
            'class="signal" stroke-linecap="round" stroke-dasharray="20 364" pathLength="384"',
        )
        for x, y in [(147, 118), (221, 48), (258, 144), (360, 105), (322, 33)]:
            emit(f'<g class="star" style="animation-delay:-{(x + y) % 7 / 2}s">')
            flare(x, y, 24)
            emit("</g>")
            dot(x, y, 3.3, hot)
            line(f"M{x - 8} {y}h16m-8 -8v16", hot, 1, 0.9)
        ridge(
            [
                (0, 118),
                (148, 134),
                (195, 186),
                (260, 164),
                (277, 178),
                (310, 165),
                (360, 127),
                (433, 140),
            ],
            dark,
            0.62,
            6,
        )
        for x, y, h in [
            (297, 192, 43),
            (309, 176, 26),
            (327, 166, 24),
            (378, 143, 50),
            (389, 135, 34),
            (399, 138, 75),
            (416, 140, 97),
        ]:
            pine(x, y, h, dark)
    elif n == 3:
        flare(315, 83, 102, False)
        dot(315, 83, 39, hot)
        ridge([(0, 95), (203, 142), (285, 109), (339, 133), (437, 91)], distant, 1.3)
        ridge([(0, 139), (151, 115), (315, 163), (420, 121)], mid, 0.66, 5)

        def roof(x, y, w, c):
            path(f"M{x} 223V{y}l{w / 2} -14 {w / 2} 14V223Z", c)
            for k in range(x + 6, x + w - 3, 8):
                if rand(0, 1) > 0.37:
                    path(f"M{k} {y + 5}h3v6h-3Z", hot, 0.8)

        for x in range(124, 444, 26):
            roof(x, rng.randrange(143, 174), 28, front)
        path("M224 203V86H274V203Z M218 86L228 78 249 22 270 78 280 86Z", dark)
        line("M249 15V34M220 86H278M219 137H279", dark, 4)
        dot(249, 21, 2, hot)
        path("M249 26L267 79H254Z", mid)
        flare(249, 111, 38, False)
        dot(249, 111, 18, hot)
        for j in range(12):
            a = pi * j / 6
            dot(249 + 15 * cos(a), 111 + 15 * sin(a), 1, front)
        line("M241 105L249 111", dark, 2.4)
        line("M249 111L256 99", dark, 2.4, 1, 'class="hand"')
        dot(249, 111, 1.8, dark)
        for j in [234, 246, 258]:
            path(f"M{j} 145h5v18h-5z", hot, 0.8)
        for x in range(130, 454, 37):
            roof(x, rng.randrange(171, 204), 40, dark)
        for x in [320, 379, 395, 420]:
            pine(x, 212, rng.randrange(53, 89), dark)
    elif n == 4:
        for j in range(45):
            line(
                f"M98 {24 + j}Q194 {112 + j} 282 {47 + j * 0.45:.1f}T460 {15 + j}",
                glow,
                1.8,
                0.022 + 0.002 * j,
            )
        path("M302 38a20 20 0 1 0 18 25A19 19 0 0 1 302 38Z", hot)
        ridge([(0, 95), (148, 127), (211, 106), (271, 141), (360, 112), (440, 139)], distant, 1)
        ridge([(0, 121), (212, 149), (322, 176), (448, 112)], mid, 0.8, 7)
        path("M0 162H440V232H0Z", "url(#lake)")
        emit('<g class="water">')
        for j in range(132):
            line(f"M{rand(140, 425):.1f} {rand(164, 221):.1f}h{rand(3, 18):.1f}", glow, 1, 0.42)
        emit("</g>")
        for x in [210, 352]:
            path(f"M{x - 4} 174V70h8V174Z", dark)
            line(f"M{x - 7} 76h14M{x - 7} 85h14", dark, 3)
            flare(x, 70, 13)
        for x in range(76, 472, 142):
            line(f"M{x - 8} 76q71 93 142 0", dark, 2.8)
            line(f"M{x - 8} 75q71 93 142 0", hot, 0.9)
            for j in range(1, 14):
                k = j / 14
                line(f"M{x - 8 + 142 * k:.1f} {76 + 186 * k * (1 - k):.1f}V136", dark, 1.25)
        line("M0 136H450", dark, 7)
        line("M0 131H450", hot, 1.8, 1, 'stroke-dasharray="2 5"')
        for delay in (0, -4.5):
            emit(f'<g class="car" opacity="0" style="animation-delay:{delay}s">')
            dot(0, 128, 13, "url(#halo)")
            line("M-7 128H1", hot, 2.5, 1, 'stroke-linecap="round"')
            dot(-10, 128, 1.5, "#ff8c6a")
            emit("</g>")
        ridge([(0, 138), (199, 159), (282, 222), (385, 179), (446, 130)], dark, 0.68, 8)
        for x in (178, 188, 403, 418):
            pine(x, 172, rand(53, 98), dark)
    else:
        flare(260, 103, 113, False)
        dot(260, 103, 46, hot)
        for i in range(5):
            line(f"M212 {110 + i * 7}h96", glow, 1 + i)
        for x, y in [(191, 56), (215, 44), (236, 54)]:
            path(f"M{x} {y}q5 -1 7 3q4 -6 10 -5q-7 2 -10 8Z", dark)
        for layer, c in enumerate([distant, mid, front, dark]):
            x = 80
            while x < 432:
                w = rng.randrange(17, 36)
                y = rng.randrange(97, 154) + layer * 23
                if layer == 2 and 295 < x < 328:
                    y = 75
                    line(f"M{x + w // 2} 36V81", c, 2)
                    emit('<g class="star">')
                    flare(x + w // 2, 36, 13)
                    emit("</g>")
                path(f"M{x} 226V{y}h{w}V226Z M{x + 4} {y}v-8h{w - 10}v8Z", c)
                for q in range(y + 5, 217, 8):
                    for k in range(x + 4, x + w - 3, 6):
                        if rand(0, 1) > 0.63:
                            window = (k * 37 + q * 17 + layer) % 23
                            if window < 9:
                                emit(
                                    f'<g class="lit" style="animation-delay:-{window * 0.87:.2f}s">'
                                )
                            path(f"M{k} {q}h3v4h-3Z", hot, round(rand(0.43, 1), 2))
                            if window < 9:
                                emit("</g>")
                x += w + 1
    return "\n".join(out)
