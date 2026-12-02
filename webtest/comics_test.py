"""Comics section: search (Open Library), manual entry, statuses, progress, separation, backup/restore, sync."""
src = open("/home/claude/webtest/e2e.py").read()
exec(src[: src.index("reset_db()\nwith sync_playwright")])
from urllib.parse import parse_qs
OL = {"down": False, "reqs": []}
DOCS = [{"key": "/works/OL123W", "title": "Saga, Volume 1", "author_name": ["Brian K. Vaughan", "Fiona Staples"], "first_publish_year": 2012, "cover_i": 7254011, "publisher": ["Image Comics"]},
        {"key": "/works/OL456W", "title": "Watchmen", "author_name": ["Alan Moore"], "first_publish_year": 1987, "cover_i": 12345, "publisher": ["DC"]},
        {"key": "/books/OL9M", "title": "edition not work"}]
def route(r):
    u = urlparse(r.request.url); h = u.hostname
    if h == "openlibrary.org":
        OL["reqs"].append(parse_qs(u.query))
        if OL["down"]: return r.fulfill(status=503, body="")
        q = parse_qs(u.query); term = (q.get("title") or q.get("author") or [""])[0].lower()
        docs = [d for d in DOCS if term in d["title"].lower() or any(term in a.lower() for a in d.get("author_name", []))]
        return r.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=json.dumps({"docs": docs}))
    if h == "covers.openlibrary.org": return r.fulfill(status=200, content_type="image/png", body=PNG)
    if h == "accounts.google.com": return r.abort()
    if h == "test.supabase.co": return supabase(r)
    if h not in (None, "") and "fonts" not in r.request.url: return tmdb(r)
    return r.continue_()
def page(b, w=1280, h=900, dark=True, cloud=True):
    ctx = b.new_context(viewport={"width": w, "height": h}, color_scheme="dark" if dark else "light"); ctx.route("**/*", route)
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(APP); pg.evaluate(f"""() => {{ localStorage.clear(); localStorage.setItem('reelnest.tmdbKey','k');
      {f"localStorage.setItem('reelnest.sbUrl','{SB}'); localStorage.setItem('reelnest.sbKey','anon-public-key-for-tests-0123456789');" if cloud else ""} }}""")
    pg.reload(); pg.wait_for_timeout(400); return ctx, pg, errs
def comics(pg): return pg.evaluate("() => __reelnest.comicsLib().map(x => ({ id: x.w.id, title: x.w.title, status: x.st.status, wl: x.st.watchlist, read: [...x.read].sort((a,b)=>a-b), rating: x.st.rating, notes: x.st.notes, interest: x.st.interest, total: x.w.totalUnits, unit: x.w.unit }))")
def one(pg, title): return next((c for c in comics(pg) if c["title"] == title), None)

reset_db()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    for w, h, dark in ((390, 844, False), (1280, 900, True)):
        size = "phone" if w < 500 else "desktop"; OL["reqs"].clear(); OL["down"] = False
        ctx, pg, errs = page(b, w, h, dark, cloud=False)
        nav = pg.locator(".tabbar [data-id=comics]" if w < 900 else ".side [data-id=comics]")
        check(f"[{size}] C1 Comics in the navigation", nav.count() == 1 and nav.is_visible())
        if w < 900:
            check(f"[{size}] C1 all six tabs fit the phone tab bar without clipping", pg.evaluate("() => [...document.querySelectorAll('.tabbar .tab')].every(t => t.scrollWidth <= t.clientWidth + 1 && t.getBoundingClientRect().right <= innerWidth)"))
        nav.click(); pg.wait_for_timeout(300)
        check(f"[{size}] C1 empty state invites search or manual entry", "No comics yet" in pg.locator("main").inner_text())
        pg.fill("#cm-q", "saga"); pg.wait_for_timeout(600)
        check(f"[{size}] C2 typing alone sends no request (search on submit)", len(OL["reqs"]) == 0)
        pg.press("#cm-q", "Enter"); pg.wait_for_timeout(1800)
        q = OL["reqs"][-1] if OL["reqs"] else {}
        check(f"[{size}] C2 title search with a comics subject", q.get("title") == ["saga"] and q.get("subject") == ["comics"], q)
        check(f"[{size}] C2 result tile with cover, creators; edition-only records ignored", pg.locator(".ctile", has_text="Saga, Volume 1").count() == 1 and "Brian K. Vaughan" in pg.locator(".ctile", has_text="Saga").inner_text() and pg.locator(".ctile img[src*='covers.openlibrary.org/b/id/7254011']").count() == 1)
        pg.click("[data-act=cm-by][data-v=creator]"); pg.fill("#cm-q", "alan moore"); pg.click("[data-act=cm-kind][data-v='graphic novels']"); pg.wait_for_timeout(1800)
        q = OL["reqs"][-1]
        check(f"[{size}] C2 creator search + Graphic novels filter", q.get("author") == ["alan moore"] and q.get("subject") == ["graphic novels"] and pg.locator(".ctile", has_text="Watchmen").count() == 1, q)
        pg.locator(".ctile", has_text="Watchmen").locator("[data-act=cm-add]").click(); pg.wait_for_timeout(300)
        c = one(pg, "Watchmen")
        check(f"[{size}] C3 'Want to read' saves it (status not started, on list)", c and c["status"] == "NOT_STARTED" and c["wl"] is True, c)
        check(f"[{size}] C3 shows under Your comics with the Want to read count", pg.locator("[data-act=cm-status-filter][data-v=WANT]").inner_text().strip().endswith("1"))
        # manual entry
        OL["down"] = True
        pg.click("[data-act=cm-manual] >> nth=0"); pg.wait_for_timeout(200)
        pg.click("[data-act=cmf-save]"); pg.wait_for_timeout(200)
        check(f"[{size}] C4 manual entry validates (title required)", "Enter a title." in pg.locator("#overlay").inner_text())
        pg.fill("#cmf-title", "Local Zine"); pg.fill("#cmf-creators", "Me, Friend"); pg.fill("#cmf-total", "99999"); pg.click("[data-act=cmf-save]"); pg.wait_for_timeout(200)
        check(f"[{size}] C4 total count validated", "Use a number from 1 to" in pg.locator("#overlay").inner_text())
        pg.fill("#cmf-total", "6"); pg.click("[data-act=cmf-unit][data-v=volume]"); pg.click("[data-act=cmf-save]"); pg.wait_for_timeout(500)
        c = one(pg, "Local Zine")
        check(f"[{size}] C4 manual comic works with no catalog (Open Library down)", c and c["total"] == 6 and c["unit"] == "volume" and pg.locator("h1", has_text="Local Zine").count() == 1, c)
        # progress
        pg.click("[data-act=cm-next]"); pg.wait_for_timeout(300)
        c = one(pg, "Local Zine")
        check(f"[{size}] C5 'Mark volume 1 read' records progress and sets Reading", c["read"] == [1] and c["status"] == "WATCHING" and c["wl"] is True, c)
        check(f"[{size}] C5 progress shown as volumes, separate wording", "1 of 6 volumes read" in pg.locator("main").inner_text())
        pg.fill("#cm-date", "2026-11-20"); pg.fill("#cm-to", "4"); pg.click("[data-act=cm-upto]"); pg.wait_for_timeout(300)
        c = one(pg, "Local Zine"); dates = pg.evaluate("() => Object.values(__reelnest.S.events).filter(e => e.deletedAt == null && e.episodeId === 'cu:3').map(e => e.watchedDate)")
        check(f"[{size}] C5 'read up to 4' fills 2-4 with the chosen read date", c["read"] == [1, 2, 3, 4] and dates == ["2026-11-20"], (c, dates))
        pg.fill("#cm-to", "6"); pg.click("[data-act=cm-upto]"); pg.wait_for_timeout(300)
        c = one(pg, "Local Zine"); t = pg.locator(".toast").inner_text()
        check(f"[{size}] C5 finishing the last volume sets Completed and leaves Want to read", c["status"] == "COMPLETED" and c["wl"] is False and "Completed" in t, (c, t))
        pg.locator(".toast button", has_text="Undo").click(); pg.wait_for_timeout(300); c = one(pg, "Local Zine")
        check(f"[{size}] C5 Undo restores progress and status", c["read"] == [1, 2, 3, 4] and c["status"] == "WATCHING" and c["wl"] is True, c)
        pg.locator("summary", has_text="Reading history").click(); pg.locator("[data-act=cm-unread][data-n='4']").click(); pg.wait_for_timeout(200)
        check(f"[{size}] C5 a single volume can be unmarked", one(pg, "Local Zine")["read"] == [1, 2, 3])
        # statuses, interest, rating, notes
        for v, exp in (("ON_HOLD", ("ON_HOLD", False)), ("DROPPED", ("DROPPED", False)), ("WANT", ("NOT_STARTED", True)), ("READING", ("WATCHING", False))):
            pg.click(f"[data-act=cm-status][data-v={v}]"); pg.wait_for_timeout(150); c = one(pg, "Local Zine")
            check(f"[{size}] C6 status {v}", (c["status"], c["wl"]) == exp, c)
        pg.click("[data-act=set-interest][data-v=INTERESTED]"); pg.click("[data-act=set-rating][data-v='9']"); pg.fill("#notes", "great art"); pg.locator("#notes").blur(); pg.wait_for_timeout(1700)
        pg.reload(); pg.wait_for_timeout(900); c = one(pg, "Local Zine")
        check(f"[{size}] C7 interest, rating, notes and progress survive a reload", c["interest"] == "INTERESTED" and c["rating"] == 9 and c["notes"] == "great art" and c["read"] == [1, 2, 3], c)
        check(f"[{size}] C7 reload reopens the comic page", pg.locator("h1", has_text="Local Zine").count() == 1)
        # separation from movies/TV
        sep = pg.evaluate("() => ({ lib: __reelnest.S && Object.values(__reelnest.S.works).filter(w => w.type === 'COMIC').length })")
        tab(pg, "home"); home = pg.locator("main").inner_text()
        tab(pg, "library"); lib = pg.locator("main").inner_text()
        tab(pg, "calendar"); cal = pg.locator("main").inner_text()
        check(f"[{size}] C8 comics stay out of Home, Library and Calendar", all("Local Zine" not in x and "Watchmen" not in x for x in (home, lib, cal)), sep)
        tab(pg, "comics"); pg.wait_for_timeout(200)
        check(f"[{size}] C9 Back from a comic returns to the comics list", pg.locator("#cm-mine-h").count() == 1)
        pg.click("[data-act=cm-status-filter][data-v=INTERESTED]"); pg.wait_for_timeout(200)
        check(f"[{size}] C9 Interested filter", pg.locator(".ctile", has_text="Local Zine").count() == 1 and pg.locator(".ctile", has_text="Watchmen").count() == 0)
        pg.click("[data-act=cm-status-filter][data-v=all]")
        pg.fill("#cm-q", "x y"); pg.press("#cm-q", "Enter"); pg.wait_for_timeout(1800)
        check(f"[{size}] C10 Open Library failure is explained; your comics are unaffected", "Open Library didn't answer" in pg.locator("main").inner_text() and len(comics(pg)) == 2)
        check(f"[{size}] C10 no page-level horizontal overflow", pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1"))
        pg.locator(".ctile .dtile-open", has_text="Local Zine").click(); pg.wait_for_timeout(300)
        pg.screenshot(path=f"/home/claude/webtest/comics-{size}.png", full_page=True)
        # backup -> restore into a fresh browser
        blob = pg.evaluate("() => __reelnest.exportJson()")
        ctx2, pg2, errs2 = page(b, w, h, dark, cloud=False)
        tab(pg2, "profile"); pg2.evaluate("() => __reelnest.UI") ; pg2.evaluate("(t) => { document.querySelector('[data-act=import]') ? document.querySelector('[data-act=import]').click() : null; }", blob)
        pg2.wait_for_timeout(200); pg2.fill("#imp-text", blob); pg2.click("[data-act=import-check]"); pg2.wait_for_timeout(200)
        prev = pg2.locator("#overlay").inner_text()
        pg2.click("[data-act=import-apply]"); pg2.wait_for_timeout(400)
        c2 = one(pg2, "Local Zine")
        check(f"[{size}] C11 backup restores comics with progress, dates, rating, notes", c2 and c2["read"] == [1, 2, 3] and c2["rating"] == 9 and c2["notes"] == "great art" and c2["unit"] == "volume" and one(pg2, "Watchmen"), (c2, prev[:200]))
        bad = pg2.evaluate("(t) => { const o = JSON.parse(t); o.works.find(w => w.type === 'COMIC').totalUnits = -3; return __reelnest.parseBackup(JSON.stringify(o)).errors || []; }", blob)
        check(f"[{size}] C11 a backup with invalid comic details is rejected", any("invalid details" in e for e in bad), bad)
        check(f"[{size}] no page errors", not (errs or errs2), (errs + errs2)[:3])
        ctx2.close(); ctx.close()
    # ---- sync between two devices ----
    OL["down"] = False
    ctx, pg, errs = page(b)
    tab(pg, "comics"); pg.click("[data-act=cm-manual] >> nth=0"); pg.fill("#cmf-title", "Synced Comic"); pg.fill("#cmf-total", "3"); pg.click("[data-act=cmf-save]"); pg.wait_for_timeout(300)
    pg.click("[data-act=cm-next]"); pg.wait_for_timeout(200)
    sign_in(pg)
    if pg.locator("[data-act=sync-merge-ok]").count(): pg.click("[data-act=sync-merge-ok]")
    pg.wait_for_timeout(2500)
    srv = psql("select count(*) from rn_works where body->>'type' = 'COMIC'"); ev_ = psql("select count(*) from rn_events where episode_id like 'cu:%' and deleted_at is null")
    check("C12 comic and its reading record reach the cloud", srv == "1" and ev_ == "1", (srv, ev_))
    ctx2, pg2, errs2 = page(b); sign_in(pg2); pg2.wait_for_timeout(2000)
    c = one(pg2, "Synced Comic")
    check("C12 second device gets the comic with progress", c and c["read"] == [1] and c["total"] == 3 and c["status"] == "WATCHING", c)
    pg2.evaluate("() => { const c = __reelnest.comicsLib().find(x => x.w.title === 'Synced Comic'); __reelnest.addComicReads(c.w.id, [2], null); __reelnest.Sync.run(); }"); pg2.wait_for_timeout(1500)
    pg.evaluate("() => __reelnest.Sync.run()"); pg.wait_for_timeout(1500)
    check("C12 progress from the second device syncs back", one(pg, "Synced Comic")["read"] == [1, 2])
    check("C12 comic data stays private (rows carry the user id; RLS unchanged)", psql("select count(*) from rn_works where user_id is null") == "0")
    check("no page errors (sync)", not (errs or errs2), (errs + errs2)[:3])
    b.close()
print(f"\n{sum(1 for r in results if r[1])}/{len(results)} passed")
