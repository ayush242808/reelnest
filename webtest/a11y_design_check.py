"""Design guard rails for the v42 redesign, at phone, tablet and desktop widths in both themes.

Fails on: visible text below 13px, horizontal scrolling, buttons/links smaller than 24x24 CSS px
(WCAG 2.2 target size minimum), tab-bar items smaller than 44px tall, text colour pairs below 4.5:1
on solid backgrounds, and page errors. Screens: Home, Discover, a title page, Library, Calendar, Profile.
"""
src = open("/home/claude/webtest/e2e.py").read()
exec(src[: src.index("reset_db()\nwith sync_playwright")])

SCAN = r"""() => {
  const out = { small: [], tiny: [], overflow: 0, lowc: [] };
  const vis = (el) => { const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' && +cs.opacity !== 0 && r.bottom > 0 && r.top < innerHeight * 3; };
  const lum = (c) => { const m = c.match(/[\d.]+/g); if (!m) return null; const k = c.startsWith('color(') ? 1 : 255;  // color(srgb 0-1 ...) vs rgb(0-255 ...)
    const [r, g, b] = m.slice(0, 3).map((v) => { v /= k; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; });
    return { L: .2126 * r + .7152 * g + .0722 * b, a: m.length > 3 ? +m[3] : 1 }; };
  const bgOf = (el) => { for (let e = el; e; e = e.parentElement) { const cs = getComputedStyle(e);
      if (cs.backgroundImage !== 'none' || e.tagName === 'IMG') return null;          // over a picture or gradient: not measured here
      const l = lum(cs.backgroundColor); if (l && l.a >= .99) return l; if (l && l.a > .05) return null; }
    return lum(getComputedStyle(document.body).backgroundColor); };
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n; (n = walker.nextNode());) {
    const t = n.textContent.trim(); if (!t) continue;
    const el = n.parentElement; if (!el || !vis(el) || el.closest('.sr, [aria-hidden=true] svg, .gsi-slot, .poster .ph, textarea')) continue;
    const cs = getComputedStyle(el), fs = parseFloat(cs.fontSize);
    if (fs < 12.95) out.small.push(fs + 'px: ' + t.slice(0, 40));
    const fg = lum(cs.color), bg = bgOf(el);
    if (fg && bg && fg.a >= .99) { const r = (Math.max(fg.L, bg.L) + .05) / (Math.min(fg.L, bg.L) + .05);
      const need = (fs >= 24 || (fs >= 18.66 && +cs.fontWeight >= 700)) ? 3 : 4.5;
      if (r < need - 0.05 && !el.closest('[disabled], .out')) out.lowc.push(r.toFixed(2) + ': ' + t.slice(0, 40)); }
  }
  for (const el of document.querySelectorAll('button, a[href], [role=button], input, select, summary')) {
    if (!vis(el) || el.closest('.cal-grid, .rating, p, .gsi-slot')) continue;     // inline links in sentences are exempt (WCAG 2.5.8)
    const r = el.getBoundingClientRect();
    if (r.width < 23.5 || r.height < 23.5) out.tiny.push(Math.round(r.width) + 'x' + Math.round(r.height) + ' ' + (el.dataset.act || el.className || el.tagName) + ' ' + (el.textContent || '').trim().slice(0, 20));
  }
  out.overflow = document.documentElement.scrollWidth - innerWidth;
  out.tabH = [...document.querySelectorAll('.tabbar .tab')].filter(vis).map((t) => Math.round(t.getBoundingClientRect().height));
  return out;
}"""

reset_db()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    for dark in (True, False):
        for w in (360, 390, 430, 768, 1280):
            ctx, pg, errs = new_page(b, w=w, h=900, dark=dark)
            pg.goto(APP); pg.wait_for_timeout(500); add_panchayat(pg)     # a series with episodes in the library
            theme = "dark" if dark else "light"
            for screen in ("home", "discover", "detail", "library", "calendar", "profile"):
                if screen == "detail":
                    tab(pg, "library"); pg.locator(".grid .tile, .lrow").first.click(); pg.wait_for_timeout(700)
                else:
                    tab(pg, screen); pg.wait_for_timeout(500)
                r = pg.evaluate(SCAN)
                tag = f"[{theme} {w}] {screen}"
                check(f"{tag}: no text below 13px", not r["small"], r["small"][:5])
                check(f"{tag}: no sideways scrolling", r["overflow"] <= 1, r["overflow"])
                check(f"{tag}: buttons and links at least 24x24", not r["tiny"], r["tiny"][:5])
                check(f"{tag}: text contrast >= 4.5:1 (3:1 large) on solid backgrounds", not r["lowc"], r["lowc"][:5])
                if w < 900: check(f"{tag}: tab bar items at least 44px tall", r["tabH"] and min(r["tabH"]) >= 44, r["tabH"])
                if w in (360, 1280) and screen in ("discover", "detail", "library"):
                    pg.screenshot(path=f"/home/claude/webtest/design-{screen}-{w}-{theme}.png")
            check(f"[{theme} {w}] no page errors", not errs, errs[:3])
            ctx.close()
    b.close()

print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
