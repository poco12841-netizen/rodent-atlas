import re
from common import *

DATE_FMTS = ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%m/%d/%Y %H:%M:%S",
             "%m/%d/%Y %I:%M:%S %p", "%m/%d/%Y %H:%M", "%m/%d/%Y", "%Y-%m-%d")

def to_iso(v):
    # Turns an ArcGIS date value (milliseconds or text) into an ISO date.
    # Returns "" when the value is empty or unreadable. Nothing is invented.
    if isinstance(v, (int, float)) and v > 0:
        return datetime.fromtimestamp(v / 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    if isinstance(v, str) and v.strip():
        t = v.strip()
        for cand in (t, t[:19]):
            for fmt in DATE_FMTS:
                try:
                    return datetime.strptime(cand, fmt).strftime("%Y-%m-%dT%H:%M:%S")
                except ValueError:
                    pass
    return ""

def arcgis(c, url, where, cat, date_hint=None):
    meta = get(url, {"f": "json"})
    flds = {f["name"]: f["type"] for f in meta["fields"]}
    low = {n.lower(): n for n in flds}
    oid = meta.get("objectIdFieldName") or next(
        n for n, t in flds.items() if t == "esriFieldTypeOID")
    dates = [n for n, t in flds.items() if t == "esriFieldTypeDate"]
    # Use the date column we name explicitly when it exists in this layer.
    # Only guess when no column was named (or the named one is missing).
    date_f = low.get(date_hint.lower()) if date_hint else None
    if date_f is None:
        date_f = pick(dates, [r"creat", r"open", r"initi", r"add",
                              r"request", r"date", r".*"])
    cat_f = low.get(cat.lower())
    st_f = pick(list(flds), [r"^status$", r"status"])
    lat_f = low.get("latitude") or low.get("lat")
    lon_f = low.get("longitude") or low.get("lon") or low.get("long")
    step = min(int(meta.get("maxRecordCount") or 1000), 2000)
    print(f"   columns: id={oid} date={date_f} category={cat_f} status={st_f}")
    # Other "created/opened" style columns, used only when the main date is empty.
    good, bad = r"creat|open|submit|receiv|request|initi|report|add", r"clos|updat|resolv|modif|edit|due|complet"
    spare = [n for n, t in flds.items() if n != date_f
             and t in ("esriFieldTypeDate", "esriFieldTypeString")
             and re.search(good, n, re.I) and not re.search(bad, n, re.I)
             and (t == "esriFieldTypeDate" or re.search(r"date|time|dt", n, re.I))]
    date_fields = ([date_f] if date_f else []) + spare
    print(f"   date columns tried: {date_fields}")
    no_date = total = 0
    keep = [x for x in dict.fromkeys([oid, cat_f, st_f, lat_f, lon_f] + date_fields) if x]
    # Some servers reject certain query options with a 400 error.
    # Try three ways, remember the first one that works, show every error.
    modes = [("normal", True, "*"), ("no-order", False, "*"),
             ("few-fields", False, ",".join(keep))]
    mode, errors, off = None, [], 0
    while True:
        feats, d, first = None, None, mode is None
        for m in ([mode] if mode else modes):
            p = {"where": where, "outFields": m[2], "returnGeometry": "true",
                 "outSR": 4326, "resultOffset": off,
                 "resultRecordCount": step, "f": "json"}
            if m[1]:
                p["orderByFields"] = oid
            try:
                d = get(url + "/query", p)
                feats, mode = d.get("features", []), m
                if first and m is not modes[0]:
                    print(f"   NOTE: query mode '{m[0]}' worked")
                break
            except Exception as e:
                errors.append(f"[{m[0]}] {e}")
                print(f"   query mode '{m[0]}' failed: {e}")
        if feats is None:
            raise Exception(" | ".join(errors)[:600])
        if not feats:
            break
        for f in feats:
            a, g = f.get("attributes", {}), f.get("geometry") or {}
            lon, lat = g.get("x"), g.get("y")
            if lat is None and lat_f and lon_f:
                lat, lon = a.get(lat_f), a.get(lon_f)
            created = ""
            for dn in date_fields:
                created = to_iso(a.get(dn))
                if created:
                    break
            total += 1
            if not created:
                no_date += 1
            c.add(a.get(oid), a.get(cat_f), "", created,
                  a.get(st_f) if st_f else "", lat, lon)
        off += len(feats)
        if len(feats) < step and not d.get("exceededTransferLimit"):
            break
    if no_date:
        print(f"   NOTE: {no_date} of {total} rows have no readable date")
    return c

def detroit():
    u = "https://services2.arcgis.com/qvkbeam7Wirps6zC/arcgis/rest/services/improve_detroit/FeatureServer/0"
    c = Collector("detroit", "services2.arcgis.com improve_detroit layer 0")
    return arcgis(c, u, "request_type='Rodent Extermination'", "request_type", "created_at")

def baltimore():
    # Baltimore publishes one layer per year. "current" holds the newest year.
    base = ("https://services1.arcgis.com/UWYHeuuJISiGmgXx/arcgis/rest/services/"
            "311_Customer_Service_Requests_{}/FeatureServer/0")
    c = Collector("baltimore", "services1.arcgis.com 311_Customer_Service_Requests yearly layers 2023-current")
    w = "SRType IN ('SW-Rat Rubout','SW-Rat Rubout Follow-up','HCD-Rodents')"
    for y in ("2023", "2024", "2025", "current"):
        try:
            c.source = f"services1.arcgis.com 311_Customer_Service_Requests_{y} layer 0"
            arcgis(c, base.format(y), w, "SRType", "CreatedDate")
        except Exception as e:
            print(f"   WARNING: Baltimore layer {y} failed: {e}")
    return c

def dc():
    c = Collector("washington-dc", "")
    w = ("SERVICECODEDESCRIPTION IN ('Rodent Inspection and Treatment',"
         "'DC Health Rodent & Vector Control')")
    base = "https://maps2.dcgis.dc.gov/dcgis/rest/services/DCGIS_DATA/ServiceRequests/FeatureServer/"
    # Layers: 15 = 2023, 16 = 2024, 18 = 2025, 21 = 2026
    for n in (21, 18, 16, 15):
        try:
            c.source = f"maps2.dcgis.dc.gov ServiceRequests layer {n}"
            arcgis(c, base + str(n), w, "SERVICECODEDESCRIPTION", "ADDDATE")
        except Exception as e:
            print(f"   WARNING: DC layer {n} failed: {e}")
    return c

def pittsburgh():
    rid = "5202679a-d243-402e-b82a-63189995a942"
    c = Collector("pittsburgh", f"data.wprdc.org/{rid}")
    api = "https://data.wprdc.org/api/3/action/datastore_search"
    off, names = 0, None
    while True:
        d = get(api, {"resource_id": rid, "limit": 30000, "offset": off,
                      "filters": json.dumps({"subject": "Rodent Control"})})["result"]
        recs = d["records"]
        if names is None:
            names = [f["id"] for f in d["fields"]]
            id_c = pick(names, [r"^request_?id$", r"^_id$"])
            date_c = pick(names, [r"creat", r"open", r"date"])
            lat_c = pick(names, [r"^lat", r"^y$"])
            lon_c = pick(names, [r"^lon", r"^lng", r"^x$"])
            st_c = pick(names, [r"^status"])
            print(f"   columns: id={id_c} date={date_c} lat={lat_c} lon={lon_c} status={st_c}")
        for r in recs:
            c.add(r.get(id_c), r.get("subject"), r.get("request_type"),
                  r.get(date_c), r.get(st_c), r.get(lat_c), r.get(lon_c))
        if len(recs) < 30000:
            break
        off += 30000
    return c
