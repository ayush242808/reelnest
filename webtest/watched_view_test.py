"""Library: Watched movies / Watched series views, and clearing watched movies off the watchlist."""
src = open("/home/claude/webtest/e2e.py").read()
exec(src[: src.index("reset_db()\nwith sync_playwright")])
reset_db()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    for w, h in ((1280, 900), (390, 844)):
        size = "phone" if w < 500 else "desktop"
        ctx, pg, errs = new_page(b, w=w, h=h, cloud=False)
        add_panchayat(pg)
        pg.evaluate("""() => { const R = __reelnest;
          R.openCatalogItem && 0;
          const mk = (title, type) => R.createManual({ type, title, isAnime: false });
          const a = mk('Old Movie', 'MOVIE'), b = mk('Fresh Movie', 'MOVIE'), c = mk('Unseen Movie', 'MOVIE'), d = mk('Finished Show', 'SERIES');
          R.ensureState(a); R.addWatch(a, null, '2025-01-01'); R.setField(a, 'watchlist', true);   // old data: watched but still on watchlist
          R.ensureState(b); R.addWatch(b, null, R.S && new Date().toISOString().slice(0,10));
          R.ensureState(c); R.setField(c, 'watchlist', true);
          R.ensureState(d); R.setField(d, 'status', 'COMPLETED');
          R.markEpisodes('tmdb:series:61145', ['tmdb:ep:9001']); R.render(); }""")
        nav = pg.locator(".side .tab" if w >= 900 else ".tabbar .tab").all_inner_texts()
        check(f"[{size}] W0 no separate Watched tab: six tabs, Watched lives inside Library", [x.strip() for x in nav] == ["Home", "Discover", "Library", "Comics", "Calendar", "Profile"], nav)
        if w < 900: check(f"[{size}] W0 all six tabs fit the phone tab bar without clipping", pg.evaluate("() => [...document.querySelectorAll('.tabbar .tab')].every(t => t.scrollWidth <= t.clientWidth + 1 && t.getBoundingClientRect().right <= innerWidth)"))
        tab(pg, "library"); pg.wait_for_timeout(300)
        check(f"[{size}] W0 Library opens on All titles with a Watched switch", pg.locator("[data-act=lib-view][data-v=all]").get_attribute("aria-pressed") == "true" and pg.locator("[data-act=lib-view][data-v=watched]").count() == 1)
        pg.click("[data-act=lib-view][data-v=watched]"); pg.wait_for_timeout(300)
        wm, ws = pg.locator("[data-act=wd-kind][data-v=movie]"), pg.locator("[data-act=wd-kind][data-v=series]")
        check(f"[{size}] W1 separate Movies and Series options with counts", wm.count() == 1 and ws.count() == 1 and wm.inner_text().strip().endswith("2") and ws.inner_text().strip().endswith("2"), (wm.inner_text(), ws.inner_text()))
        wm.click(); pg.wait_for_timeout(300); t = pg.locator("main").inner_text()
        check(f"[{size}] W2 Watched movies: only watched movies, most recent first", "Fresh Movie" in t and "Old Movie" in t and "Unseen Movie" not in t and "Panchayat" not in t and t.index("Fresh Movie") < t.index("Old Movie"), t[:400])
        check(f"[{size}] W3 offers to clear watched movies still on the watchlist", pg.locator("[data-act=wl-review]").count() == 1)
        pg.click("[data-act=wl-review]"); pg.wait_for_timeout(300)
        prev = pg.locator("#overlay").inner_text()
        check(f"[{size}] W3 preview lists the movie before anything changes", "Old Movie" in prev and pg.evaluate("() => Object.values(__reelnest.S.works).filter(w => w.title === 'Old Movie').map(w => __reelnest.S.states[w.id].watchlist)[0]") is True, prev[:200])
        pg.click("[data-act=modal-ok]"); pg.wait_for_timeout(300)
        check(f"[{size}] W3 confirmed: removed from watchlist, still watched", pg.evaluate("() => { const w = Object.values(__reelnest.S.works).find(w => w.title === 'Old Movie'); return [__reelnest.S.states[w.id].watchlist, Object.values(__reelnest.S.events).filter(e => e.workId === w.id && !e.deletedAt).length]; }") == [False, 1])
        ws.click(); pg.wait_for_timeout(300); t = pg.locator("main").inner_text()
        check(f"[{size}] W4 Watched series: completed and started series only", "Finished Show" in t and "Panchayat" in t and "Old Movie" not in t and "Fresh Movie" not in t, t[:400])
        pg.locator("[data-act=open]", has_text="Finished Show").first.click(); pg.wait_for_timeout(500); pg.locator("[data-act=back]").first.click(); pg.wait_for_timeout(400)
        check(f"[{size}] W5 Back from a title returns to Watched", pg.locator("[data-act=wd-kind]").count() == 2)
        pg.click("[data-act=lib-view][data-v=all]"); pg.wait_for_timeout(200)
        check(f"[{size}] W5 'All titles' shows the full library again", "Unseen Movie" in pg.locator("main").inner_text()); pg.click("[data-act=lib-view][data-v=watched]")
        check(f"[{size}] W6 no horizontal overflow", pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1"))
        wm.click(); pg.wait_for_timeout(200); pg.screenshot(path=f"/home/claude/webtest/watched-{size}.png")
        check(f"[{size}] no page errors", not errs, errs[:3])
        ctx.close()
    b.close()
print(f"\n{sum(1 for r in results if r[1])}/{len(results)} passed")
