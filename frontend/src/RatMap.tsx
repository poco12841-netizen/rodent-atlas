
import { useEffect, useRef } from "react";
import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";

type P = [number, number, number];

function toGeo(points: P[]): GeoJSON.FeatureCollection<GeoJSON.Point> {
  return {
    type: "FeatureCollection",
    features: points.map(([lat, lng, n]) => ({
      type: "Feature",
      properties: { n },
      geometry: {
        type: "Point",
        coordinates: [lng, lat],
      },
    })),
  };
}

export default function RatMap({ points }: { points: P[] }) {
  const box = useRef<HTMLDivElement>(null);
  const map = useRef<maplibregl.Map | null>(null);
  const selectedMarker = useRef<maplibregl.Marker | null>(null);
  const latest = useRef(points);

  latest.current = points;

  useEffect(() => {
    if (!box.current) return;

    const m = new maplibregl.Map({
      container: box.current,
      style:
        "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
      center: [-73.95, 40.72],
      zoom: 9.5,
      cooperativeGestures: true,
    });

    map.current = m;

    m.addControl(
      new maplibregl.NavigationControl({ visualizePitch: true }),
      "top-right"
    );

    m.on("load", () => {
      m.addSource("pts", {
        type: "geojson",
        data: toGeo(latest.current),
      });

      m.addLayer({
        id: "heat",
        type: "heatmap",
        source: "pts",
        maxzoom: 14,
        paint: {
          "heatmap-weight": [
            "interpolate",
            ["linear"],
            ["get", "n"],
            0,
            0,
            50,
            1,
          ],
          "heatmap-intensity": [
            "interpolate",
            ["linear"],
            ["zoom"],
            9,
            1,
            14,
            2.5,
          ],
          "heatmap-radius": [
            "interpolate",
            ["linear"],
            ["zoom"],
            9,
            16,
            14,
            34,
          ],
          "heatmap-opacity": 0.88,
          "heatmap-color": [
            "interpolate",
            ["linear"],
            ["heatmap-density"],
            0,
            "rgba(0,0,0,0)",
            0.2,
            "#073b4c",
            0.4,
            "#00a6c7",
            0.65,
            "#00d9ff",
            0.85,
            "#a6f000",
            1,
            "#eaff00",
          ],
        },
      });

      m.addLayer({
        id: "points",
        type: "circle",
        source: "pts",
        minzoom: 11,
        paint: {
          "circle-radius": [
            "interpolate",
            ["linear"],
            ["zoom"],
            11,
            3,
            15,
            7,
          ],
          "circle-color": "#c8ff00",
          "circle-opacity": 0.8,
          "circle-stroke-width": 1,
          "circle-stroke-color": "#101820",
        },
      });

      m.on("click", "points", (event) => {
        const feature = event.features?.[0];
        if (!feature) return;

        const coordinates = (
          feature.geometry as GeoJSON.Point
        ).coordinates;

        const properties = feature.properties as { n?: number };

        const el = document.createElement("div");
        el.className = "rat-selected-marker";
        el.setAttribute("aria-label", "Selected map location");

        selectedMarker.current?.remove();

        selectedMarker.current = new maplibregl.Marker({
          element: el,
          anchor: "center",
        })
          .setLngLat([coordinates[0], coordinates[1]])
          .addTo(m);

        new maplibregl.Popup({ offset: 18, closeButton: true })
          .setLngLat([coordinates[0], coordinates[1]])
          .setHTML(
            `<div class="atlas-popup">
              <strong>Selected grid cell</strong>
              <span>${Number(properties.n || 0).toLocaleString()} requests</span>
            </div>`
          )
          .addTo(m);
      });

      m.on("mouseenter", "points", () => {
        m.getCanvas().style.cursor = "pointer";
      });

      m.on("mouseleave", "points", () => {
        m.getCanvas().style.cursor = "";
      });
    });

    return () => {
      selectedMarker.current?.remove();
      selectedMarker.current = null;
      m.remove();
      map.current = null;
    };
  }, []);

  useEffect(() => {
    const currentMap = map.current;
    if (!currentMap) return;

    const update = () => {
      const source = currentMap.getSource(
        "pts"
      ) as maplibregl.GeoJSONSource | undefined;

      if (source) {
        source.setData(toGeo(points));
      }
    };

    if (currentMap.isStyleLoaded()) {
      update();
    } else {
      currentMap.once("load", update);
    }
  }, [points]);

  return (
    <div className="atlas-map-frame">
      <div
        ref={box}
        className="atlas-map"
        role="region"
        aria-label="Interactive map of New York City rodent-related 311 requests"
      />
      <div className="map-legend">
        <span><i className="legend-cyan" /> Lower concentration</span>
        <span><i className="legend-lime" /> Higher concentration</span>
      </div>
    </div>
  );
}
