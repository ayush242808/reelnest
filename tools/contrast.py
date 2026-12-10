#!/usr/bin/env python3
"""Check WCAG contrast of ReelNest's design tokens in both themes. Standard library only.

    python3 tools/contrast.py        # prints every pair, exits 1 if any text pair is below 4.5:1
                                     # (or a non-text pair below 3:1)

Tokens are read from the :root (light) and :root[data-theme="dark"] blocks in index.html,
so this stays correct when the colours change.
"""
import re, sys, pathlib

SRC = (pathlib.Path(__file__).resolve().parent.parent / "index.html").read_text(encoding="utf-8")

def block(selector):
    i = SRC.index(selector + " {")
    return SRC[i:SRC.index("}", i)]

def tokens(text):
    return {k: v.lower() for k, v in re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6})", text)}

LIGHT = tokens(block(":root"))
DARK = dict(LIGHT, **tokens(block(':root[data-theme="dark"]')))

def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

def ratio(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)

# (foreground, background, minimum). 4.5 = normal text, 3.0 = icons / outlines / state indicators.
PAIRS = [
    ("ink", "bg", 4.5), ("ink", "surface", 4.5), ("ink", "surface-2", 4.5), ("ink", "elevated", 4.5), ("ink", "seg-on", 4.5),
    ("ink-2", "bg", 4.5), ("ink-2", "surface", 4.5), ("ink-2", "surface-2", 4.5),
    ("ink-muted", "bg", 4.5), ("ink-muted", "surface", 4.5), ("ink-muted", "surface-2", 4.5), ("ink-muted", "elevated", 4.5),
    ("ink", "accent-soft", 4.5), ("ink-muted", "accent-soft", 4.5), ("accent-text", "accent-soft", 4.5),
    ("accent-text", "bg", 4.5), ("accent-text", "surface", 4.5), ("accent-text", "surface-2", 4.5),
    ("accent-ink", "accent", 4.5),
    ("warn", "bg", 4.5), ("warn", "surface", 4.5), ("good", "surface", 4.5),
    ("perf-ink", "perf-bg", 4.5), ("go-ink", "go-bg", 4.5),
    ("tp-ink", "bg", 4.5), ("tp-ink", "surface", 4.5), ("skip-ink", "bg", 4.5), ("skip-ink", "surface", 4.5),
    ("tp-line", "surface", 3.0), ("skip-line", "surface", 3.0), ("accent", "bg", 3.0), ("accent", "surface-2", 3.0),
    ("bg", "ink", 4.5),  # toast: page colour on ink
]

bad = 0
for name, T in (("light", LIGHT), ("dark", DARK)):
    print(f"== {name}")
    for fg, bg, need in PAIRS:
        if fg not in T or bg not in T:
            print(f"  ??   missing token {fg} or {bg}"); bad += 1; continue
        r = ratio(T[fg], T[bg]); ok = r >= need; bad += not ok
        print(f"  {'ok ' if ok else 'BAD'} {r:5.2f} (>= {need})  {fg} {T[fg]} on {bg} {T[bg]}")
print("all pairs pass" if not bad else f"{bad} pair(s) below target")
sys.exit(1 if bad else 0)
