"""MAL score in verdicts, shown separately with vote counts (Discover, title page, Library)."""
src = open("/home/claude/webtest/mal_test.py").read()
exec(src[: src.index("reset_db()\nwith sync_playwright")])
AOT = {"id": 1429, "media_type": "tv", "name": "Attack on Titan", "first_air_date": "2013-04-07", "genre_ids": [16], "original_language": "ja", "poster_path": "/a.jpg", "vote_average": 8.7, "vote_count": 7000, "origin_country": ["JP"]}
SHOWS[1429].update(vote_average=8.7, vote_count=7000)
h0 = h
def h2(route):
    u = urlparse(route.request.url)
    if u.hostname not in ("query.wikidata.org",) and "/mal/" not in u.path and "search/" in u.path:
        return route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=json.dumps({"page": 1, "total_pages": 1, "results": [AOT]}))
    if u.hostname == "query.wikidata.org":
        from urllib.parse import parse_qs
        q = parse_qs(u.query)["query"][0]
        if "VALUES" in q:
            LOG.append("wd-batch")
            ids = re.findall(r'"(\d+)"', q.split("VALUES")[1].split("}")[0]); prop = re.search(r"wdt:(P\d+) \?t", q).group(1)
            rows = [{"t": {"value": t}, "mal": {"value": m}} for t in ids for m in WD.get(f"{prop}:{t}", [])]
            return route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=json.dumps({"results": {"bindings": rows}}))
    return h0(route)
reset_db()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    for w, hh, dark in ((1280, 900, True), (390, 844, False)):
        size = "phone" if w < 500 else "desktop"; MODE.update(mal="ok", wd="ok"); LOG.clear()
        ctx = b.new_context(viewport={"width": w, "height": hh}, color_scheme="dark" if dark else "light")
        ctx.route("**/*", lambda r: r.abort() if urlparse(r.request.url).hostname == "accounts.google.com" else supabase(r) if urlparse(r.request.url).hostname == "test.supabase.co"
                  else h2(r) if urlparse(r.request.url).hostname not in (None, "") and "fonts" not in r.request.url else r.continue_())
        pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(APP); pg.evaluate("() => { localStorage.clear(); localStorage.setItem('reelnest.tmdbKey','k'); }"); pg.reload(); pg.wait_for_timeout(400)
        tab(pg, "discover"); pg.fill("#disc-q", "Attack on"); pg.wait_for_timeout(2500)
        t = pg.locator(".dtile", has_text="Attack on Titan").first.inner_text()
        check(f"[{size}] S1 Discover anime tile shows MAL score separately with votes", "MAL 8.55" in t and "2.8M votes" in t, t)
        v = pg.evaluate("() => { const it = __reelnest.discFind('tmdb:series:1429'); return null; }")
        check(f"[{size}] S2 anime verdict is MAL alone: 8.55 from 2.8M votes -> Perfection 8.5 (TMDB 8.7 not mixed in)", "Perfection\n8.5" in t or "Perfection 8.5" in t, t)
        check(f"[{size}] S2 Wikidata asked once for the whole screen (batched)", LOG.count("wd-batch") == 1, LOG)
        pg.locator(".dtile", has_text="Attack on Titan").first.locator(".dtile-open").click(); pg.wait_for_timeout(2500)
        rl = pg.locator(".ratings-line").first.inner_text()
        check(f"[{size}] S3 title page: MAL score with the full vote count", "8.55" in rl and "2.8M votes" in rl and "2,800,000 votes" in pg.locator(".ratings-line a.sc", has_text="MAL").get_attribute("aria-label") and "From MyAnimeList votes" in rl, rl)
        pg.click("[data-act=lib-add-watchlist]"); pg.wait_for_timeout(400)
        tab(pg, "library"); pg.wait_for_timeout(1500)
        lt = pg.locator("main").inner_text()
        check(f"[{size}] S4 Library card shows verdict and MAL score with votes", "MAL 8.55 (2.8M)" in lt and any(x in lt for x in ("Perfection", "Go for It")), lt[-300:])
        pg.click("[data-act=lib-grid]"); pg.wait_for_timeout(500); lt2 = pg.locator("main").inner_text()
        check(f"[{size}] S4 also in the other Library layout", "MAL 8.55 (2.8M)" in lt2, lt2[-300:])
        pg.click("[data-act=lib-grid]")
        check(f"[{size}] S5 MAL data not written to storage", pg.evaluate("() => !JSON.stringify(localStorage).includes('8.55')"))
        pg.screenshot(path=f"/home/claude/webtest/malscore-{size}.png")
        check(f"[{size}] no page errors", not errs, errs[:3])
        ctx.close()
    # MAL not configured: verdict still shows from other sources
    ctx = b.new_context(viewport={"width": 1280, "height": 900}); MODE["mal"] = "unconfigured"
    ctx.route("**/*", lambda r: supabase(r) if urlparse(r.request.url).hostname == "test.supabase.co" else h2(r) if urlparse(r.request.url).hostname not in (None, "") and "fonts" not in r.request.url else r.continue_())
    pg = ctx.new_page(); pg.goto(APP); pg.evaluate("() => { localStorage.clear(); localStorage.setItem('reelnest.tmdbKey','k'); }"); pg.reload(); pg.wait_for_timeout(400)
    tab(pg, "discover"); pg.fill("#disc-q", "Attack on"); pg.wait_for_timeout(2500)
    t = pg.locator(".dtile", has_text="Attack on Titan").first.inner_text()
    check("S6 without MAL, anime still gets a verdict from TMDB and no MAL line", "MAL" not in t and any(x in t for x in ("Perfection", "Go for It", "Time Pass")), t)
    b.close()
print(f"\n{sum(1 for r in results if r[1])}/{len(results)} passed")
