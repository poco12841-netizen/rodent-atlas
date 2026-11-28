import re
from common import *
from socrata import socrata, DATE_T
from other_sources import arcgis, detroit, dc, baltimore, pittsburgh


def prince_georges():
    domain, ds = "data.princegeorgescountymd.gov", "y8p6-7ur2"
    meta = get(f"https://{domain}/api/views/{ds}.json")
    names = [x["fieldName"] for x in meta["columns"]
             if not x["fieldName"].startswith(":")]
    col = pick(names, [r"^service_name$", r"^request_type$", r"type_name", r"^type$"])
    print("   type column:", col, "| all columns:", names)
    if not col:
        raise Exception("no type column found")
    where = f"{col} in ('Rodents','Infestation of Bugs and/or Rodents')"
    return socrata("prince-georges-county", domain, ds, where, col)


def socrata_into(c, domain, ds, label_pats, needle):
    # Reads one Socrata dataset into an EXISTING collector (so several
    # datasets of the same city can be merged and de-duplicated).
    c.source = f"{domain}/{ds}"
    meta = get(f"https://{domain}/api/views/{ds}.json")
    cols = [(x["fieldName"], x.get("dataTypeName", ""))
            for x in meta["columns"] if not x["fieldName"].startswith(":")]
    names = [n for n, _ in cols]
    type_cols = [n for n in names if any(re.search(p, n) for p in label_pats)]
    if not type_cols:
        raise Exception("no request-type column found")
    where = " OR ".join(f"upper({n}) like '%{needle}%'" for n in type_cols)
    dates = [n for n, t in cols if t in DATE_T]
    date_c = pick(dates, [r"creat", r"open", r"request", r"submit",
                          r"receiv", r"date", r"time", r".*"])
    lat_c = pick(names, [r"^latitude$", r"^lat$", r"_lat$", r"_latitude$"])
    lon_c = pick(names, [r"^longitude$", r"^long$", r"^lng$", r"^lon$",
                         r"_long$", r"_lon$", r"_lng$", r"_longitude$"])
    pt_c = next((n for n, t in cols if t in ("point", "location")), None)
    id_c = pick(names, [r"^(unique_key|sr_number|service_request_id|service_request_number|ticket_id|case_id|request_id|objectid|id)$",
                        r"request.*id", r"request.*number", r"_id$"])
    st_c = pick(names, [r"^status$", r"status"])
    cat_c = type_cols[0]
    print(f"   {ds}: type={cat_c} id={id_c} date={date_c} lat={lat_c} lon={lon_c} point={pt_c} status={st_c}")
    sel = [x for x in dict.fromkeys([id_c, date_c, lat_c, lon_c, pt_c, st_c, cat_c]) if x]
    url = f"https://{domain}/resource/{ds}.json"
    off = 0
    while True:
        page = get(url, {"$select": ",".join(sel), "$where": where,
                         "$order": ":id", "$limit": 50000, "$offset": off})
        for r in page:
            lat, lon = r.get(lat_c), r.get(lon_c)
            p = r.get(pt_c) if pt_c else None
            if (lat in (None, "") or lon in (None, "")) and isinstance(p, dict):
                if "latitude" in p:
                    lat, lon = p.get("latitude"), p.get("longitude")
                elif "coordinates" in p:
                    lon, lat = p["coordinates"][0], p["coordinates"][1]
            c.add(r.get(id_c), r.get(cat_c), "", r.get(date_c),
                  r.get(st_c), lat, lon)
        if len(page) < 50000:
            break
        off += 50000
    return c


def dallas():
    # Dallas 311 is split into one dataset per period. Only the older ones
    # contain rodent requests, so the data ends around 2019.
    c = Collector("dallas", "")
    domain = "www.dallasopendata.com"
    datasets = ["chqn-8pms", "ck87-itnp", "5rf5-zfyb", "shgm-yzbp",
                "mkg8-nbs6", "m36q-vtbr", "4n3h-rfqm"]
    ok = 0
    for ds in datasets:
        try:
            socrata_into(c, domain, ds,
                         [r"service_request_type", r"^type$", r"request_type"], "RODENT")
            ok += 1
        except Exception as e:
            print(f"   WARNING: Dallas dataset {ds} failed: {e}")
    if ok == 0:
        raise Exception("no Dallas dataset could be read")
    return c


def evanston():
    u = ("https://services3.arcgis.com/RVAJnWJd9M0xRdYG/arcgis/rest/services/"
         "311_Service_Requests_(2013_to_2022)/FeatureServer/0")
    c = Collector("evanston", "services3.arcgis.com 311_Service_Requests_(2013_to_2022)")
    return arcgis(c, u, "Title IN ('Dead Rodent-Rat','Rodents- Rats')",
                  "Title", "Date_Created")


def hartford():
    base = ("https://utility.arcgis.com/usrsvcs/servers/"
            "fa056981accc4bb993ff2f85573bf7dd/rest/services/"
            "Service_Requests_2015_to_Current/FeatureServer")
    c = Collector("hartford", "Hartford Service_Requests_2015_to_Current")
    meta = get(base, {"f": "json"})
    items = (meta.get("layers") or []) + (meta.get("tables") or [])
    print("   layers found:", [(x["id"], x["name"]) for x in items])
    for x in items:
        try:
            c.source = f"Hartford Service Requests layer {x['id']} ({x['name']})"
            arcgis(c, f"{base}/{x['id']}",
                   "UPPER(USER_Record_Type) LIKE '%RODENT%'", "USER_Record_Type")
        except Exception as e:
            print(f"   WARNING: Hartford layer {x['id']} failed: {e}")
    return c


def buffalo():
    # Buffalo: only the newer dataset (May 2024 on) has real coordinates.
    # The old one (2008-2024) has placeholder coordinates, so it is skipped
    # until its addresses can be geocoded. No coordinates are invented.
    c = Collector("buffalo", "")
    socrata_into(c, "data.buffalony.gov", "3tj7-3tdz",
                 [r"^type$", r"request_type", r"service_request_type"], "RODENT")
    return c


def austin():
    # Austin 311 (one dataset, 2014 on). Not verified yet: if there is no
    # rodent request type, the city will simply have 0 records and be hidden.
    c = Collector("austin", "")
    socrata_into(c, "data.austintexas.gov", "xwdj-i9he",
                 [r"sr_type_desc", r"^sr_type$", r"request_type"], "RODENT")
    return c


def census_geocode(addresses, city, state):
    # Free US Census batch geocoder. Returns {address: (lat, lon)} for the
    # addresses it could match. Unmatched addresses get no coordinates.
    import io, uuid, urllib.request
    url = "https://geocoding.geo.census.gov/geocoder/locations/addressbatch"
    uniq = sorted(set(a for a in addresses if a))
    out = {}
    for i in range(0, len(uniq), 5000):
        chunk = uniq[i:i + 5000]
        buf = io.StringIO()
        w = csv.writer(buf)
        for k, a in enumerate(chunk):
            w.writerow([k, a, city, state, ""])
        boundary = uuid.uuid4().hex
        body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"benchmark\"\r\n\r\nPublic_AR_Current\r\n"
                f"--{boundary}\r\nContent-Disposition: form-data; name=\"addressFile\"; filename=\"a.csv\"\r\n"
                f"Content-Type: text/csv\r\n\r\n{buf.getvalue()}\r\n--{boundary}--\r\n").encode("utf-8")
        req = urllib.request.Request(url, data=body, headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}"})
        text = None
        for attempt in range(3):
            try:
                text = urllib.request.urlopen(req, timeout=300).read().decode("utf-8", "replace")
                break
            except Exception as e:
                print(f"   geocoder retry {attempt + 1}: {e}")
        if text is None:
            continue
        for row in csv.reader(io.StringIO(text)):
            if len(row) >= 6 and row[2] == "Match" and "," in row[5]:
                try:
                    lon, lat = row[5].split(",")
                    out[chunk[int(row[0])]] = (float(lat), float(lon))
                except Exception:
                    pass
        print(f"   geocoded {len(out)} of {len(uniq)} addresses so far")
    return out


def norfolk():
    # Norfolk publishes NO coordinates, only an address. Coordinates here are
    # looked up with the free US Census geocoder (approximate, address-based).
    domain, ds = "data.norfolk.gov", "nbyu-xjez"
    c = Collector("norfolk", f"{domain}/{ds} (addresses geocoded by US Census)")
    meta = get(f"https://{domain}/api/views/{ds}.json")
    cols = [(x["fieldName"], x.get("dataTypeName", ""))
            for x in meta["columns"] if not x["fieldName"].startswith(":")]
    names = [n for n, _ in cols]
    type_c = pick(names, [r"service_request_type", r"request_type", r"^type$"])
    if not type_c:
        raise Exception("no request-type column found")
    dates = [n for n, t in cols if t in DATE_T]
    date_c = pick(dates, [r"creat", r"open", r"request", r"submit", r"date", r".*"])
    id_c = pick(names, [r"^(service_request_id|request_id|id|case_id|objectid)$",
                        r"request.*id", r"request.*number", r"_id$"])
    st_c = pick(names, [r"^status$", r"status"])
    addr_c = pick(names, [r"^location$", r"^address$", r"address", r"street"])
    print(f"   {ds}: type={type_c} id={id_c} date={date_c} status={st_c} address={addr_c}")
    if not addr_c:
        raise Exception("no address column found")
    sel = [x for x in dict.fromkeys([id_c, date_c, st_c, addr_c, type_c]) if x]
    where = f"{type_c} in ('Rat Observed','Potential Rat Harborage')"
    url = f"https://{domain}/resource/{ds}.json"
    recs, off = [], 0
    while True:
        page = get(url, {"$select": ",".join(sel), "$where": where,
                         "$order": ":id", "$limit": 50000, "$offset": off})
        recs.extend(page)
        if len(page) < 50000:
            break
        off += 50000
    print(f"   {len(recs)} records, geocoding addresses...")
    addrs = [r.get(addr_c) for r in recs if isinstance(r.get(addr_c), str)]
    geo = census_geocode(addrs, "Norfolk", "VA")
    for r in recs:
        a = r.get(addr_c)
        lat, lon = geo.get(a, (None, None)) if isinstance(a, str) else (None, None)
        c.add(r.get(id_c), r.get(type_c), "", r.get(date_c),
              r.get(st_c), lat, lon)
    return c


def boston():
    # Boston 311 is published on CKAN as one table per year, plus a new
    # system that started in Nov 2026 with different column names.
    c = Collector("boston", "")
    api = "https://data.boston.gov/api/3/action/datastore_search"
    old_tables = [
        "e6013a93-1321-4f2a-bf91-8d8a02f1e62f",
        "dff4d804-5031-443a-8409-8344efd0e5c8",
        "9d7c2214-4709-478a-a2e8-fb2020a5bb94",
        "1a0b420d-99f1-4887-9851-990b2a5a6e17",
    ]
    new_table = "254adca6-64ab-4c5c-9fc0-a6da622be185"
    jobs = [(r, "type", ["Rodent Activity", "Rat Bite"]) for r in old_tables]
    jobs.append((new_table, "service_name", ["Rat Activity"]))
    for rid, fcol, vals in jobs:
        try:
            c.source = f"data.boston.gov/{rid}"
            off, names = 0, None
            while True:
                d = get(api, {"resource_id": rid, "limit": 30000, "offset": off,
                              "filters": json.dumps({fcol: vals})})["result"]
                recs = d["records"]
                if names is None:
                    names = [f["id"] for f in d["fields"]]
                    id_c = pick(names, [r"case_enquiry_id", r"enquiry", r"^_id$"])
                    date_c = pick(names, [r"open_dt", r"open_date", r"creat"])
                    lat_c = pick(names, [r"^lat"])
                    lon_c = pick(names, [r"^lon", r"^lng"])
                    st_c = pick(names, [r"case_status", r"status"])
                    print(f"   {rid}: id={id_c} date={date_c} lat={lat_c} lon={lon_c} status={st_c}")
                for r in recs:
                    c.add(r.get(id_c), r.get(fcol), "", r.get(date_c),
                          r.get(st_c), r.get(lat_c), r.get(lon_c))
                if len(recs) < 30000:
                    break
                off += 30000
        except Exception as e:
            print(f"   WARNING: Boston table {rid} failed: {e}")
    return c


TASKS = [
    ("new-york", lambda: socrata("new-york", "data.cityofnewyork.us", "erm2-nwe9",
        "complaint_type='Rodent'", "complaint_type", "descriptor")),
    ("chicago", lambda: socrata("chicago", "data.cityofchicago.org", "v6vf-nfxy",
        "sr_type='Rodent Baiting/Rat Complaint'", "sr_type")),
    ("san-francisco", lambda: socrata("san-francisco", "data.sfgov.org", "vw6y-z8j6",
        "service_details='Infestation_Rodent_Insect'", "service_details", "service_subtype")),
    ("cincinnati", lambda: socrata("cincinnati", "data.cincinnati-oh.gov", "gcej-gmiw",
        "sr_type in ('RATS','MICE-BLD')", "sr_type", "sr_type_desc")),
    ("cambridge", lambda: socrata("cambridge", "data.cambridgema.gov", "2z9k-mv9g",
        "issue_category='Rodent Sighting'", "issue_category", "issue_type")),
    ("baton-rouge", lambda: socrata("baton-rouge", "data.brla.gov", "bktv-u9ua",
        "type='RODENT'", "type")),
    ("new-orleans", lambda: socrata("new-orleans", "data.nola.gov", "2jgv-pqrq",
        "request_reason in ('Rodent Complaint (Rats)','Rodent Complaint (Mice & Rats)')",
        "request_reason", "request_type")),
    ("kansas-city", lambda: socrata("kansas-city", "data.kcmo.org", "d4px-6rwg",
        "issue_sub_type='Rats'", "issue_sub_type", "issue_type")),
    ("boston", boston),
    ("detroit", detroit),
    ("washington-dc", dc),
    ("baltimore", baltimore),
    ("pittsburgh", pittsburgh),
    ("prince-georges-county", prince_georges),
    ("dallas", dallas),
    ("evanston", evanston),
    ("hartford", hartford),
    ("buffalo", buffalo),
    ("austin", austin),
    ("norfolk", norfolk),
]

summary = []
for name, fn in TASKS:
    print(f"\n== {name}", flush=True)
    try:
        c = fn()
        path = f"{OUT}/{c.city_id}.csv.gz"
        with gzip.open(path, "wt", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(HEAD)
            w.writerows(c.rows)
        ds = [r[5] for r in c.rows if r[5]]
        summary.append({
            "city": c.city_id, **c.st, "kept": len(c.rows),
            "first_date": min(ds) if ds else None,
            "last_date": max(ds) if ds else None,
            "sources": sorted(x for x in c.sources if x)})
        print("   DONE:", len(c.rows), "kept", flush=True)
    except Exception as e:
        print("   FAILED:", e, flush=True)
        summary.append({"city": name, "error": str(e)})

with open(f"{OUT}/data_summary.json", "w") as f:
    json.dump({"run_at": RUN_TS, "version": VERSION, "cities": summary}, f, indent=2)

print("\n=== SUMMARY ===")
print("city | fetched | no_coords | bad_coords | duplicates | kept | first_date | last_date")
for s in summary:
    if "error" in s:
        print(f"{s['city']} | FAILED: {s['error'][:150]}")
    else:
        print(f"{s['city']} | {s['fetched']} | {s['no_coords']} | {s['bad_coords']} | "
              f"{s['duplicates']} | {s['kept']} | {s['first_date']} | {s['last_date']}")
