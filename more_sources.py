import re
from common import *
from socrata import DATE_T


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
