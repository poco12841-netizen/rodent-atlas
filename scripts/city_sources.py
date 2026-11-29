import re
from common import *
from socrata import socrata, DATE_T


def parse_xy(v):
    # Reads text such as "(32.77, -96.79)" or "POINT (-96.79 32.77)".
    # Returns (lat, lon), or (None, None) when it is not a US coordinate pair.
    nums = re.findall(r"-?\d+\.\d+", v)
    if len(nums) >= 2:
        a, b = float(nums[0]), float(nums[1])
        if 24 <= a <= 50 and -125 <= b <= -65:
            return a, b
        if 24 <= b <= 50 and -125 <= a <= -65:
            return b, a
    return None, None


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
    # No usual coordinate column? Look for a text column that holds a
    # coordinate pair (the values are checked one by one, nothing is guessed).
    if not pt_c and not (lat_c and lon_c):
        pt_c = next((n for n in names
                     if re.search(r"location|geocod|coord|point|lat.?long", n)
                     and n not in (id_c, date_c, st_c, cat_c)), None)
        if pt_c:
            print(f"   {ds}: no standard coordinate column, trying text column {pt_c}")
        else:
            print(f"   {ds}: NO COORDINATE COLUMN FOUND. All columns: {cols}")
    print(f"   {ds}: type={cat_c} id={id_c} date={date_c} lat={lat_c} lon={lon_c} point={pt_c} status={st_c}")
    sel = [x for x in dict.fromkeys([id_c, date_c, lat_c, lon_c, pt_c, st_c, cat_c]) if x]
    url = f"https://{domain}/resource/{ds}.json"
    off = 0
    total = with_xy = 0
    while True:
        page = get(url, {"$select": ",".join(sel), "$where": where,
                         "$order": ":id", "$limit": 50000, "$offset": off})
        for r in page:
            lat, lon = r.get(lat_c), r.get(lon_c)
            p = r.get(pt_c) if pt_c else None
            if (lat in (None, "") or lon in (None, "")) and p is not None:
                if isinstance(p, dict):
                    if "latitude" in p:
                        lat, lon = p.get("latitude"), p.get("longitude")
                    elif "coordinates" in p:
                        lon, lat = p["coordinates"][0], p["coordinates"][1]
                elif isinstance(p, str):
                    lat, lon = parse_xy(p)
            total += 1
            if lat not in (None, "") and lon not in (None, ""):
                with_xy += 1
            c.add(r.get(id_c), r.get(cat_c), "", r.get(date_c),
                  r.get(st_c), lat, lon)
        if len(page) < 50000:
            break
        off += 50000
    print(f"   {ds}: {total} rows read, {with_xy} with coordinates")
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
