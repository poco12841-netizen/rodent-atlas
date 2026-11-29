
function bindEvents() {
  map.on("click", async (e) => {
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
      const zoom = await map.getSource("pts")
        .getClusterExpansionZoom(
          cluster.properties.cluster_id
        );

      map.easeTo({
        center: cluster.geometry.coordinates,
        zoom
      });
      return;
    }

    const f = features.find(
      item => item.layer.id === "point"
    );

    if (!f) return;

    const cityIndex = Number(f.properties.ci);
    const recordIndex = Number(f.properties.k);
    const c = cities[cityIndex];
    const k = recordIndex;

    if (!c || !Number.isInteger(k) || k < 0 || k >= c.n) {
      return;
    }

    selectMapPoint(f.geometry.coordinates);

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
      .setLngLat(f.geometry.coordinates)
      .setDOMContent(rec)
      .addTo(map);
  });

  map.on("mousemove", (e) => {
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
