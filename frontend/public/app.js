
const CAP = 50000;
const $ = id => document.getElementById(id);
const fmtN = n => Number(n).toLocaleString("en-US");
const cities = [];
const selected = new Set();

let map = null;
let mapReady = false;
let pendingData = null;
let lastFilter = null;
let lastErr = "";
let bound = false;
let selectedMarker = null;

function setStatus(msg, bad) {
  const el = $("status");
  el.textContent = msg;
  el.style.color = bad ? "#ff4265" : "";
}

function installSelectionStyle() {
  if (document.getElementById("rat-selection-style")) return;

  const style = document.createElement("style");
  style.id = "rat-selection-style";
  style.textContent = `
    .rat-selected-marker {
      width: 30px;
      height: 30px;
      position: relative;
      pointer-events: none;
    }
    .rat-selected-marker::before,
    .rat-selected-marker::after {
      content: "";
      position: absolute;
      inset: 0;
      border: 2px solid #c8ff00;
      border-radius: 50%;
      animation: rat-pulse 1.8s ease-out infinite;
    }
    .rat-selected-marker::after {
      animation-delay: .9s;
    }
    .rat-selected-core {
      position: absolute;
      width: 10px;
      height: 10px;
      left: 10px;
      top: 10px;
      border-radius: 50%;
      background: #c8ff00;
      border: 2px solid #ffffff;
      box-shadow: 0 0 12px #c8ff00, 0 0 25px #00d9ff;
    }
    @keyframes rat-pulse {
      0% {
        transform: scale(.35);
        opacity: 1;
      }
      100% {
        transform: scale(2.5);
        opacity: 0;
      }
    }
    @media (prefers-reduced-motion: reduce) {
      .rat-selected-marker::before,
      .rat-selected-marker::after {
        animation: none;
      }
    }
  `;
  document.head.appendChild(style);
}

function selectMapPoint(coordinates) {
  if (selectedMarker) {
    selectedMarker.remove();
    selectedMarker = null;
  }

  installSelectionStyle();

  const el = document.createElement("div");
  el.className = "rat-selected-marker";

  const core = document.createElement("div");
  core.className = "rat-selected-core";
  el.appendChild(core);

  selectedMarker = new maplibregl.Marker({
    element: el,
    anchor: "center"
  })
    .setLngLat(coordinates)
    .addTo(map);
}

function bindEvents() {
  map.on("click", e => {
    const x = e.point.x;
    const y = e.point.y;

    const features = map.queryRenderedFeatures(
      [[x - 12, y - 12], [x + 12, y + 12]],
      { layers: ["clusters", "point"] }
    );

    if (!features.length) return;

    const cluster = features.find(
      f => f.layer.id === "clusters"
    );

    if (cluster) {
      map.getSource("pts")
        .getClusterExpansionZoom(
          cluster.properties.cluster_id,
          (err, zoom) => {
            if (err) return;

            map.easeTo({
              center: cluster.geometry.coordinates,
              zoom
            });
          }
        );
      return;
    }

    const f = features.find(
      item => item.layer.id === "point"
    );

    if (!f) return;

    const cityIndex = Number(f.properties.ci);
    const k = Number(f.properties.k);
    const c = cities[cityIndex];

    if (!c || !Number.isInteger(k) || k < 0 || k >= c.n) {
      return;
    }

    const coordinates = f.geometry.coordinates;

    selectMapPoint(coordinates);

    const t = c.t[k];

    const rows = [
      ["City", prettyName(c.id)],
      ["Category", TYPES.list[c.typ[k]]],
      ["Detail", DESCS.list[c.desc[k]]],
      ["Status", STATUSES.list[c.st[k]]],
      ["Date", t ? new Date(t * 1000).toISOString().slice(0, 10) : "n/a"],
      ["Record", c.ids[k]]
    ];

    const rec = document.createElement("div");
    rec.className = "rec";

    rows.forEach(([label, value]) => {
      if (value == null || value === "") return;

      const line = document.createElement("div");
      const lab = document.createElement("span");

      lab.textContent = label + ": ";
      line.appendChild(lab);
      line.appendChild(
        document.createTextNode(String(value))
      );

      rec.appendChild(line);
    });

    new maplibregl.Popup({
      closeButton: true,
      closeOnClick: true,
      maxWidth: "260px",
      offset: 14
    })
      .setLngLat(coordinates)
      .setDOMContent(rec)
      .addTo(map);
  });

  map.on("mousemove", e => {
    const x = e.point.x;
    const y = e.point.y;

    const features = map.queryRenderedFeatures(
      [[x - 8, y - 8], [x + 8, y + 8]],
      { layers: ["clusters", "point"] }
    );

    map.getCanvas().style.cursor =
      features.length ? "pointer" : "";
  });

  map.on("mouseleave", () => {
    map.getCanvas().style.cursor = "";
  });
}

function addLayers(silent) {
  if (mapReady) return;

  try {
    if (!map.getSource("pts")) {
      map.addSource("pts", {
        type: "geojson",
        data: pendingData || {
          type: "FeatureCollection",
          features: []
        },
        cluster: true,
        clusterRadius: 45,
        clusterMaxZoom: 13
      });
    }

    if (!map.getLayer("clusters")) {
      map.addLayer({
        id: "clusters",
        type: "circle",
        source: "pts",
        filter: ["has", "point_count"],
        paint: {
          "circle-color": [
            "step",
            ["get", "point_count"],
            "#00d9ff",
            100, "#c8ff00",
            1000, "#00a8cc"
          ],
          "circle-radius": [
            "step",
            ["get", "point_count"],
            15,
            100, 21,
            1000, 28
          ],
          "circle-opacity": 0.92,
          "circle-stroke-width": 2,
          "circle-stroke-color": "#f2f7fa"
        }
      });
    }

    if (!map.getLayer("point")) {
      map.addLayer({
        id: "point",
        type: "circle",
        source: "pts",
        filter: ["!", ["has", "point_count"]],
        paint: {
          "circle-color": "#c8ff00",
          "circle-radius": [
            "interpolate",
            ["linear"],
            ["zoom"],
            3, 1.8,
            8, 3.2,
            13, 5
          ],
          "circle-opacity": 0.88,
          "circle-stroke-width": 0.8,
          "circle-stroke-color": "#00d9ff"
        }
      });
    }

    if (!bound) {
      bindEvents();
      bound = true;
    }

    mapReady = true;
    pendingData = null;

  } catch (e) {
    lastErr = "layers: " + e.message;

    if (!silent) {
      setStatus("Map layer error: " + e.message, true);
    }
  }
}

function makeMap() {
  map = new maplibregl.Map({
    container: "map",
    center: [-96, 38],
    zoom: 3.4,
    style: {
      version: 8,
      sources: {
        base: {
          type: "raster",
          tiles: [
            "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          ],
          tileSize: 256,
          maxzoom: 19,
          attribution: "© OpenStreetMap contributors"
        }
      },
      layers: [{
        id: "base",
        type: "raster",
        source: "base",
        paint: {
          "raster-brightness-max": 0.45,
          "raster-saturation": -0.7,
          "raster-contrast": 0.1
        }
      }]
    }
  });

  map.addControl(
    new maplibregl.NavigationControl({
      showCompass: false
    }),
    "top-right"
  );

  map.on("error", e => {
    lastErr = String(
      (e.error && e.error.message) ||
      e.message ||
      "unknown"
    ).slice(0, 80);
  });

  map.once("style.load", () => addLayers(false));
  map.on("load", () => addLayers(false));
}

function pushData(fc) {
  pendingData = fc;

  if (!mapReady) addLayers(true);

  if (mapReady) {
    map.getSource("pts").setData(fc);
  }
}

function median(arr) {
  const a = Array.prototype.slice.call(arr)
    .sort((x, y) => x - y);

  return a[Math.floor(a.length / 2)];
}

function flyToCity(c) {
  if (!map || !c.n) return;

  const step = Math.max(1, Math.floor(c.n / 1000));
  const la = [];
  const lo = [];

  for (let k = 0; k < c.n; k += step) {
    la.push(c.lat[k]);
    lo.push(c.lon[k]);
  }

  map.flyTo({
    center: [median(lo), median(la)],
    zoom: 10
  });
}

function buildTypes() {
  const sel = $("type");
  const prev = sel.value;
  const counts = new Map();

  cities.forEach(c => {
    if (!c.loaded || !selected.has(c.id)) return;

    c.typeCounts.forEach((v, k) => {
      counts.set(k, (counts.get(k) || 0) + v);
    });
  });

  const arr = Array.from(counts.entries())
    .sort((a, b) => b[1] - a[1]);

  sel.innerHTML = "";

  const all = document.createElement("option");
  all.value = "-1";
  all.textContent = "All categories";
  sel.appendChild(all);

  arr.forEach(p => {
    const o = document.createElement("option");
    o.value = String(p[0]);
    o.textContent = TYPES.list[p[0]] + " (" + fmtN(p[1]) + ")";
    sel.appendChild(o);
  });

  sel.value = counts.has(+prev) ? prev : "-1";
}

function monthLabel(key) {
  const y = Math.floor(key / 12);
  const m = (key % 12) + 1;

  return y + "-" + (m < 10 ? "0" + m : m);
}

function drawChart(months) {
  const cv = $("chart");
  const g = cv.getContext("2d");

  g.clearRect(0, 0, cv.width, cv.height);
  if (!months.size) return;

  let min = Infinity;
  let max = -Infinity;
  let maxv = 0;

  months.forEach((v, k) => {
    if (k < min) min = k;
    if (k > max) max = k;
    if (v > maxv) maxv = v;
  });

  const n = max - min + 1;
  const H = cv.height;
  const bw = cv.width / n;

  months.forEach((v, k) => {
    const h = (v / maxv) * (H - 20);
    const x = (k - min) * bw;

    const gradient = g.createLinearGradient(0, H - h, 0, H);
    gradient.addColorStop(0, "#c8ff00");
    gradient.addColorStop(1, "#00d9ff");

    g.fillStyle = gradient;
    g.fillRect(x, H - 14 - h, Math.max(1, bw - 1), h);
  });

  g.fillStyle = "#9aabb8";
  g.font = "10px sans-serif";
  g.textAlign = "left";
  g.fillText(monthLabel(min), 2, H - 3);

  g.textAlign = "right";
  g.fillText(
    monthLabel(max) + "  (reports per month)",
    cv.width - 2,
    H - 3
  );
}

const part2 = document.createElement("script");
part2.src = "app2.js";
document.body.appendChild(part2);

// END OF PART 1
