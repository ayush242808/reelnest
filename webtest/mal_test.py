"""MyAnimeList panel: ID matching via Wikidata, relay states, ambiguity, manual pick, Moctale label."""
src = open("/home/claude/webtest/e2e.py").read()
exec(src[: src.index("reset_db()\nwith sync_playwright")])
import copy, re
from urllib.parse import parse_qs
def anime(i, name):
    t = copy.deepcopy(TV); t.update(id=i, name=name, original_name=name, original_language="ja", genres=[{"id": 16, "name": "Animation"}]); return t
SHOWS = {1429: anime(1429, "Attack on Titan"), 2000: anime(2000, "Two Seasons Show"), 3000: anime(3000, "Unlinked Anime")}
WD = {"P4983:1429": ["16498"], "P4983:2000": ["111", "222"], "P4983:3000": []}
MALD = {"16498": {"id": 16498, "title": "Shingeki no Kyojin", "mean": 8.55, "num_scoring_users": 2800000, "rank": 112, "media_type": "tv", "num_episodes": 25, "studios": [{"name": "Wit Studio"}],
                  "related_anime": [{"node": {"id": 25777, "title": "Shingeki no Kyojin Season 2"}, "relation_type_formatted": "Sequel"}]},
        "222": {"id": 222, "title": "Two Seasons Show 2nd Season", "mean": 7.9, "media_type": "tv", "num_episodes": 12, "related_anime": []},
        "333": {"id": 333, "title": "Unlinked Anime", "mean": 7.1, "media_type": "tv", "num_episodes": 13, "related_anime": []}}
MODE = {"mal": "unconfigured", "wd": "ok"}
LOG = []
def h(route):
    u = urlparse(route.request.url); hdr = {"Access-Control-Allow-Origin": "*"}
    def J(obj, status=200): return route.fulfill(status=status, content_type="application/json", headers=hdr, body=json.dumps(obj))
    if u.hostname == "query.wikidata.org":
        LOG.append("wd")
        if MODE["wd"] == "down": return route.abort("connectionreset")
        q = parse_qs(u.query)["query"][0]
        if "VALUES" in q:
            ids = re.findall(r'"(\d+)"', q.split("VALUES")[1].split("}")[0]); prop = re.search(r"wdt:(P\d+) \?t", q).group(1)
            return J({"results": {"bindings": [{"t": {"value": t}, "mal": {"value": m}} for t in ids for m in WD.get(f"{prop}:{t}", [])]}})
        m = re.search(r'wdt:(P\d+) "(\d+)"', q)
        return J({"results": {"bindings": [{"mal": {"value": x}} for x in WD.get(f"{m.group(1)}:{m.group(2)}", [])]}})
    if "/mal/" in u.path:
        LOG.append("mal " + u.path.split("/mal/")[1] + ("?" + u.query if u.query else ""))
        if MODE["mal"] == "unconfigured": return J({"error": "mal_not_configured"}, 503)
        if MODE["mal"] == "down": return J({"error": "upstream error"}, 502)
        m = re.search(r"/mal/anime/(\d+)$", u.path)
        if m: return J(MALD[m.group(1)]) if m.group(1) in MALD else J({"error": "not found"}, 404)
        return J({"data": [{"node": {"id": 333, "title": "Unlinked Anime", "media_type": "tv", "start_season": {"year": 2020}, "num_episodes": 13}}, {"node": {"id": 444, "title": "Unlinked Anime Movie", "media_type": "movie"}}]})
    p = u.path.replace("/3/", "/").lstrip("/"); m = re.match(r"tv/(\d+)$", p)
    if m and int(m.group(1)) in SHOWS: return J(SHOWS[int(m.group(1))])
    return tmdb(route)
def open_tv(pg, i):
    pg.evaluate("(i) => __reelnest.openCatalogItem({ key: 'tmdb:series:' + i, type: 'SERIES', providerId: i }).then((k) => __reelnest.openDetail(k || 'tmdb:series:' + i))", i); pg.wait_for_timeout(2000)
def mal(pg): s = pg.locator("section[aria-labelledby=mal-h]"); return s.inner_text() if s.count() else ""

reset_db()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    for w, hh, dark in ((1280, 900, True), (390, 844, False)):
        size = "phone" if w < 500 else "desktop"; MODE.update(mal="unconfigured", wd="ok")
        ctx = b.new_context(viewport={"width": w, "height": hh}, color_scheme="dark" if dark else "light")
        ctx.route("**/*", lambda r: r.abort() if urlparse(r.request.url).hostname == "accounts.google.com" else supabase(r) if urlparse(r.request.url).hostname == "test.supabase.co"
                  else h(r) if urlparse(r.request.url).hostname not in (None, "") and "fonts" not in r.request.url else r.continue_())
        pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(APP); pg.evaluate("() => { localStorage.clear(); localStorage.setItem('reelnest.tmdbKey','k'); }"); pg.reload(); pg.wait_for_timeout(400)
        open_tv(pg, 1429); t = mal(pg)
        check(f"[{size}] M1 anime title has a MyAnimeList section", "MyAnimeList" in t, t[:200])
        check(f"[{size}] M1 without a Client ID: limitation explained, link still offered, no invented score", "isn't connected yet" in t and "Open on MyAnimeList" in t and "MAL 8" not in t, t[:300])
        check(f"[{size}] M1 link goes to the ID-matched entry", pg.locator("section[aria-labelledby=mal-h] a", has_text="Open on MyAnimeList").get_attribute("href") == "https://myanimelist.net/anime/16498")
        MODE["mal"] = "ok"; pg.evaluate("() => { __reelnest.Related.cache.clear(); __reelnest.render(); }"); pg.wait_for_timeout(1500); t = mal(pg)
        check(f"[{size}] M2 configured: MAL score labelled third-party, with users and rank", "MAL 8.55" in t and "third-party score" in t and "Ranked #112" in t, t[:300])
        check(f"[{size}] M2 attribution and no-affiliation note", "Third-party data from MyAnimeList" in t and "not affiliated" in t)
        check(f"[{size}] M2 related seasons from MAL", "Sequel" in t and "Season 2" in t)
        check(f"[{size}] M2 MAL data not written to storage", pg.evaluate("() => !JSON.stringify(localStorage).includes('Shingeki')"))
        # ambiguous
        open_tv(pg, 2000); t = mal(pg)
        check(f"[{size}] M3 several Wikidata matches: asks you to choose, nothing picked automatically", "Choose the one that matches" in t and pg.locator("[data-act=mal-pick]").count() == 2 and "MAL 7.9" not in t, t[:300])
        pg.locator("[data-act=mal-pick][data-mal='222']").click(); pg.wait_for_timeout(1200); t = mal(pg)
        check(f"[{size}] M3 after choosing, that entry's data shows with Change match", "MAL 7.90" in t and "Change match" in t, t[:300])
        pg.reload(); pg.wait_for_timeout(600); open_tv(pg, 2000)
        check(f"[{size}] M3 choice remembered on this device", "MAL 7.90" in mal(pg))
        # no match
        open_tv(pg, 3000); t = mal(pg)
        check(f"[{size}] M4 no ID match: says so, nothing matched by name", "No confirmed MyAnimeList match" in t and "MAL 7.1" not in t, t[:200])
        pg.locator("[data-act=mal-search]").click(); pg.wait_for_timeout(1200)
        check(f"[{size}] M4 explicit search shows candidates", pg.locator("[data-act=mal-pick]").count() == 2)
        pg.locator("[data-act=mal-pick][data-mal='333']").first.click(); pg.wait_for_timeout(1200)
        check(f"[{size}] M4 picked candidate's data shows", "MAL 7.10" in mal(pg), mal(pg)[:200])
        # failure
        MODE["mal"] = "down"; pg.evaluate("() => { __reelnest.Related.cache.clear(); __reelnest.render(); }"); pg.wait_for_timeout(1200); t = mal(pg)
        check(f"[{size}] M5 provider failure: message + Retry + link, no stale score", "Retry" in t and "Open on MyAnimeList" in t and "MAL 7" not in t, t[:300])
        MODE["mal"] = "ok"; pg.locator("section[aria-labelledby=mal-h] [data-act=rel-retry]").click(); pg.wait_for_timeout(1200)
        check(f"[{size}] M5 Retry recovers", "MAL 7.10" in mal(pg))
        MODE["wd"] = "down"; pg.evaluate("(k) => { localStorage.removeItem('reelnest.malPicks'); __reelnest.MAL.picks = null; __reelnest.Related.cache.clear(); }", 0); open_tv(pg, 1429)
        check(f"[{size}] M6 Wikidata unreachable: says it couldn't check, offers Retry", "Wikidata didn't answer" in mal(pg))
        MODE["wd"] = "ok"
        # non-anime + Moctale
        pg.evaluate("() => __reelnest.openCatalogItem({ key: 'tmdb:movie:777', type: 'MOVIE', providerId: 777 }).then((k) => __reelnest.openDetail(k || 'tmdb:movie:777'))"); pg.wait_for_timeout(1500)
        check(f"[{size}] M7 non-anime has no MyAnimeList section", pg.locator("section[aria-labelledby=mal-h]").count() == 0)
        check(f"[{size}] M8 Moctale: 'rating unavailable' label, no invented score, link kept", "Moctale rating unavailable" in pg.locator(".ratings-line").first.inner_text() and pg.locator("a", has_text="See it on Moctale").count() == 1)
        check(f"[{size}] M9 no page-level horizontal overflow", pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1"))
        open_tv(pg, 1429); pg.locator("section[aria-labelledby=mal-h]").scroll_into_view_if_needed(); pg.screenshot(path=f"/home/claude/webtest/mal-{size}.png")
        check(f"[{size}] no page errors", not errs, errs[:3])
        ctx.close()
    b.close()
print(f"\n{sum(1 for r in results if r[1])}/{len(results)} passed")
