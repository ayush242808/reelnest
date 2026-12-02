"""Universe / collection / Similar titles sections on title pages."""
src = open("/home/claude/webtest/e2e.py").read()
exec(src[: src.index("reset_db()\nwith sync_playwright")])
import copy
def mv(i, t, y, coll=None):
    m = copy.deepcopy(MOVIE); m.update(id=i, title=t, original_title=t, release_date=f"{y}-05-01", belongs_to_collection=coll); return m
SW = {"id": 10, "name": "Star Wars Collection"}
MOVIES = {11: mv(11, "Star Wars", 1977, SW), 1891: mv(1891, "The Empire Strikes Back", 1980, SW), 330459: mv(330459, "Rogue One", 2016),
          348350: mv(348350, "Solo", 2018, None), 12180: mv(12180, "The Clone Wars", 2008), 1228710: mv(1228710, "The Mandalorian and Grogu", 2026),
          603: mv(603, "The Matrix", 1999, {"id": 2344, "name": "The Matrix Collection"}), 604: mv(604, "The Matrix Reloaded", 2003, {"id": 2344, "name": "The Matrix Collection"}),
          999: mv(999, "Lonely Film", 2010)}
def lite(m, kind="movie"): return {"id": m["id"], "media_type": kind, "title": m["title"], "release_date": m["release_date"], "genre_ids": [], "poster_path": "/p.jpg", "original_language": "en"}
REC = {"movie/11": [lite(MOVIES[603]), lite(MOVIES[1891]), lite(MOVIES[999])], "movie/603": [lite(MOVIES[999]), lite(MOVIES[11])], "movie/999": []}
SWTV = {82856: "The Mandalorian", 83867: "Andor"}
FAIL = {"rec": False}
def rel_tmdb(route):
    u = urlparse(route.request.url); p = u.path.replace("/3/", "/").lstrip("/")
    if u.hostname in ("image.tmdb.org", "media.themoviedb.org", "wsrv.nl", "images.weserv.nl"): return tmdb(route)
    import re
    body = None
    m = re.match(r"collection/(\d+)$", p)
    if m:
        cid = int(m.group(1)); parts = [lite(x) for x in MOVIES.values() if x.get("belongs_to_collection") and x["belongs_to_collection"]["id"] == cid]
        body = {"id": cid, "name": {10: "Star Wars Collection", 2344: "The Matrix Collection"}.get(cid, "X"), "parts": parts}
    m2 = re.match(r"(movie|tv)/(\d+)/recommendations$", p)
    if m2:
        if FAIL["rec"]: return route.fulfill(status=502, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body='{"error":"upstream error"}')
        body = {"page": 1, "results": REC.get(f"{m2.group(1)}/{m2.group(2)}", [])}
    m3 = re.match(r"movie/(\d+)$", p)
    if m3 and int(m3.group(1)) in MOVIES: body = MOVIES[int(m3.group(1))]
    m4 = re.match(r"tv/(\d+)$", p)
    if m4 and int(m4.group(1)) in SWTV:
        t = copy.deepcopy(TV); t.update(id=int(m4.group(1)), name=SWTV[int(m4.group(1))], original_name=SWTV[int(m4.group(1))], first_air_date="2019-11-12" if m4.group(1) == "82856" else "2022-09-21"); body = t
    if body is None: return tmdb(route)
    return route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=json.dumps(body))
def open_movie(pg, mid):
    pg.evaluate("(id) => __reelnest.openCatalogItem({ key: 'tmdb:movie:' + id, type: 'MOVIE', providerId: id }).then((k) => __reelnest.openDetail(k || 'tmdb:movie:' + id))", mid)
    pg.wait_for_timeout(1800)
def sec(pg, sid): return pg.locator(f"section[aria-labelledby={sid}]")
def names(pg, sid): return sec(pg, sid).locator(".dtile-title, .dtile .t, .dtile").all_inner_texts()

reset_db()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    for w, h, dark in ((1280, 900, True), (390, 844, False)):
        size = "phone" if w < 500 else "desktop"
        ctx = b.new_context(viewport={"width": w, "height": h}, color_scheme="dark" if dark else "light")
        ctx.route("**/*", lambda r: r.abort() if urlparse(r.request.url).hostname == "accounts.google.com" else supabase(r) if urlparse(r.request.url).hostname == "test.supabase.co"
                  else rel_tmdb(r) if urlparse(r.request.url).hostname not in (None, "") and "fonts" not in r.request.url else r.continue_())
        pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(APP); pg.evaluate("() => { localStorage.clear(); localStorage.setItem('reelnest.tmdbKey','k'); }"); pg.reload(); pg.wait_for_timeout(400)
        hooks = pg.evaluate("() => typeof __reelnest.openCatalogItem === 'function' && typeof __reelnest.openDetail === 'function'")
        if not hooks: print("hooks missing"); break
        open_movie(pg, 11); pg.wait_for_timeout(1500)
        u = sec(pg, "rel-uni"); txt = u.inner_text() if u.count() else ""
        check(f"[{size}] R1 Star Wars film shows 'Explore the Star Wars universe'", u.count() == 1 and "Explore the Star Wars universe" in txt, txt[:200])
        check(f"[{size}] R1 universe mixes collection films, standalone films and series", all(x in txt for x in ("The Empire Strikes Back", "Rogue One", "Solo", "The Mandalorian", "Andor")), txt[:400])
        check(f"[{size}] R1 the open title itself isn't repeated", txt.count("Star Wars\n") == 0 or "Star Wars Collection" not in txt)
        check(f"[{size}] R1 provenance label (curated, TMDB)", "Curated list" in txt and "TMDB" in txt)
        order = [t for t in ("The Empire Strikes Back", "The Clone Wars", "Rogue One", "Solo", "The Mandalorian and Grogu") if t in txt]
        check(f"[{size}] R1 release order", [txt.index(t) for t in order] == sorted(txt.index(t) for t in order), order)
        s = sec(pg, "rel-sim"); st_ = s.inner_text()
        check(f"[{size}] R2 Similar titles is a separate section with an honest label", s.count() == 1 and "TMDB's recommendations for people who liked Star Wars" in st_ and "not based on your library" in st_, st_[:300])
        check(f"[{size}] R2 items already in the universe row aren't repeated in Similar", "The Matrix" in st_ and "Empire Strikes Back" not in st_, st_[:300])
        # not interested filter
        lf = sec(pg, "rel-sim").locator(".dtile", has_text="Lonely Film")
        check(f"[{size}] R3 recommendation tiles have the watchlist and eye buttons", lf.locator(".dtile-wl").count() == 1 and lf.locator(".dtile-eye").count() == 1)
        lf.locator(".dtile-wl").click(); pg.wait_for_timeout(600)
        check(f"[{size}] R3 quick watchlist works from Similar titles (resolved via registry)", pg.evaluate("() => !!(__reelnest.S.states['tmdb:movie:999'] && __reelnest.S.states['tmdb:movie:999'].watchlist)"))
        check(f"[{size}] R3 nothing was auto-added from the universe", pg.evaluate("() => !__reelnest.S.states['tmdb:movie:1891'] && !__reelnest.S.states['tmdb:series:82856']"))
        lf.locator(".dtile-eye").click(); pg.wait_for_timeout(700); pg.locator("[data-act=watch-save]").click(); pg.wait_for_timeout(600)
        check(f"[{size}] R4 watched indicator shows on a recommendation", sec(pg, "rel-sim").locator(".dtile", has_text="Lonely Film").locator(".dtile-eye").get_attribute("aria-pressed") == "true")
        # mark Matrix not interested via the app's own function, then reload sim section
        pg.evaluate("() => { __reelnest.ensureState('tmdb:movie:603'); __reelnest.setField('tmdb:movie:603', 'interest', 'NOT_INTERESTED'); }")
        pg.evaluate("() => __reelnest.render()"); pg.wait_for_timeout(300)
        check(f"[{size}] R5 Not interested titles are excluded from Similar", "The Matrix" not in sec(pg, "rel-sim").inner_text(), sec(pg, "rel-sim").inner_text()[:200])
        # movie collection without a curated universe
        open_movie(pg, 604); pg.wait_for_timeout(1500)
        c = sec(pg, "rel-coll")
        check(f"[{size}] R6 non-universe collection is labelled as a movie collection, films only", c.count() == 1 and "The Matrix Collection" in c.inner_text() and "films only" in c.inner_text() and sec(pg, "rel-uni").count() == 0, c.inner_text()[:200] if c.count() else "none")
        # no relationship
        open_movie(pg, 999); pg.wait_for_timeout(1500)
        check(f"[{size}] R7 no universe/collection section when there is no relationship", sec(pg, "rel-uni").count() == 0 and sec(pg, "rel-coll").count() == 0)
        check(f"[{size}] R7 empty Similar state", "no recommendations" in sec(pg, "rel-sim").inner_text())
        # series member of universe
        pg.evaluate("() => __reelnest.openCatalogItem({ key: 'tmdb:series:82856', type: 'SERIES', providerId: 82856 }).then((k) => __reelnest.openDetail(k || 'tmdb:series:82856'))"); pg.wait_for_timeout(2500)
        check(f"[{size}] R8 a series in the universe shows the universe too", sec(pg, "rel-uni").count() == 1 and "Rogue One" in sec(pg, "rel-uni").inner_text())
        # failure + retry
        FAIL["rec"] = True; open_movie(pg, 1891); pg.wait_for_timeout(1500)
        t = sec(pg, "rel-sim").inner_text()
        check(f"[{size}] R9 provider failure shows 'unavailable' with Retry", "unavailable right now" in t and sec(pg, "rel-sim").locator("[data-act=rel-retry]").count() == 1, t[:200])
        FAIL["rec"] = False; sec(pg, "rel-sim").locator("[data-act=rel-retry]").click(); pg.wait_for_timeout(1500)
        check(f"[{size}] R9 Retry loads it", "unavailable" not in sec(pg, "rel-sim").inner_text())
        # layout: no horizontal page overflow
        check(f"[{size}] R10 no page-level horizontal overflow", pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1"))
        pg.screenshot(path=f"/home/claude/webtest/rel-{size}.png", full_page=False)
        check(f"[{size}] no page errors", not errs, errs[:3])
        ctx.close()
    b.close()
print(f"\n{sum(1 for r in results if r[1])}/{len(results)} passed")
