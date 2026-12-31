"""The symbol: a planet that is solid on one side and still being computed on the other. One gold cell = the changed rule."""
NIGHT, DEEP, BLUE, TEAL, GOLD, ICE = "#060D20", "#0C1B3D", "#2E7BFF", "#25D9D0", "#F2B84B", "#EAF2FF"


def mark(size=800, bg=None, mono=None, pad=.15):
    """SVG text of the symbol. bg: None = transparent; mono: one flat colour for the watermark."""
    c, R = size / 2, size * (.5 - pad); g = R / 2.5; s = g * .82; o = []
    X = lambda i: c + i * g                                          # 5 x 5 cells inscribed in the disc
    o.append(f'<clipPath id="d"><circle cx="{c}" cy="{c}" r="{R:.2f}"/></clipPath><linearGradient id="g" gradientUnits="userSpaceOnUse" x1="{c-R}" y1="{c+R}" x2="{c+R}" y2="{c-R}"><stop offset="0" stop-color="{BLUE}"/><stop offset="1" stop-color="{TEAL}"/></linearGradient><radialGradient id="b" cx=".36" cy=".3" r=".95"><stop offset="0" stop-color="#17346F"/><stop offset=".6" stop-color="{DEEP}"/><stop offset="1" stop-color="{NIGHT}"/></radialGradient>')
    if bg: o.append(f'<rect width="{size}" height="{size}" fill="url(#b)"/>')
    f = mono or "url(#g)"; o.append(f'<g clip-path="url(#d)" fill="{f}"><rect x="{c-R:.2f}" y="{c-R:.2f}" width="{R+g*.40:.2f}" height="{2*R:.2f}"/>')
    for i, k in ((1, 1.0), (2, .72)):
        for j in range(-2, 3):
            if i == 2 and (abs(j) == 2 or j == -1): continue
            q = s * k; o.append(f'<rect x="{X(i)-q/2+g*(.0 if i>1 else .02):.2f}" y="{X(j)-q/2:.2f}" width="{q:.2f}" height="{q:.2f}" rx="{q*.12:.2f}"/>')
    q = s * .86; o.append(f'</g><rect x="{X(2)-q/2:.2f}" y="{X(-1)-q/2:.2f}" width="{q:.2f}" height="{q:.2f}" rx="{q*.12:.2f}" fill="{mono or GOLD}"/>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}">{"".join(o)}</svg>'
