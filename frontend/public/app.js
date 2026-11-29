
function bindEvents() {
  map.on("click", "clusters", async (e) => {
    const feature = e.features && e.features[0];
    if (!feature) return;

    const zoom = await map.getSource("pts")
      .getClusterExpansionZoom(feature.properties.cluster_id);

    map.easeTo({
      center: feature.geometry.coordinates,
      zoom
    });
  });

  // Global map click: more reliable for touch screens.
  map.on("click", (e) => {
    const features = map.queryRenderedFeatures(e.point, {
      layers: ["point"]
    });

    if (!features.length) return;

    const feature = features[0];
    const cityIndex = Number(feature.properties.ci);
    const recordIndex = Number(feature.properties.k);
    const city = cities[cityIndex];

    if (!city || !Number.isInteger(recordIndex)) return;
    if (recordIndex < 0 || recordIndex >= city.n) return;

    const coordinates = feature.geometry.coordinates;

    selectMapPoint(coordinates);

    const time = city.t[recordIndex];

    const rows = [
      ["City", prettyName(city.id)],
      ["Category", TYPES.list[city.typ[recordIndex]]],
      ["Detail", DESCS.list[city.desc[recordIndex]]],
      ["Status", STATUSES.list[city.st[recordIndex]]],
      [
        "Date",
        time
          ? new Date(time * 1000).toISOString().slice(0, 10)
          : "n/a"
      ],
      ["Record", city.ids[recordIndex]]
    ];

    const content = document.createElement("div");
    content.className = "rec";

    rows.forEach(([label, value]) => {
      if (!value) return;

      const line = document.createElement("div");
      const title = document.createElement("span");

      title.textContent = label + ": ";
      line.appendChild(title);
      line.appendChild(document.createTextNode(String(value)));
      content.appendChild(line);
    });

    new maplibregl.Popup({
      closeButton: true,
      closeOnClick: true,
      maxWidth: "260px",
      offset: 12
    })
      .setLngLat(coordinates)
      .setDOMContent(content)
      .addTo(map);
  });

  ["clusters", "point"].forEach((layer) => {
    map.on("mouseenter", layer, () => {
      map.getCanvas().style.cursor = "pointer";
    });

    map.on("mouseleave", layer, () => {
      map.getCanvas().style.cursor = "";
    });
  });
}
