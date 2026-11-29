
import { useEffect, useMemo, useState } from "react";
import RatMap from "./RatMap";
import MonthChart from "./MonthChart";
import DataTrust from "./DataTrust";
import Methodology from "./Methodology";

type Summary = {
  meta: any;
  months: Record<string, number>;
  cells: [number, number, number, number[]][];
};

export default function App() {
  const [data, setData] = useState<Summary | null>(null);
  const [year, setYear] = useState<number | "all">("all");
  const [err, setErr] = useState("");

  useEffect(() => {
    fetch("/data/nyc_summary.json")
      .then((r) => {
        if (!r.ok) throw new Error("Data unavailable");
        return r.json();
      })
      .then(setData)
      .catch(() => setErr("Could not load the data file."));
  }, []);

  const points = useMemo(() => {
    if (!data) return [];

    const i = year === "all" ? -1 : data.meta.years.indexOf(year);

    return data.cells
      .map((c) => [
        c[0],
        c[1],
        i < 0 ? c[2] : c[3][i],
      ] as [number, number, number])
      .filter((p) => p[2] > 0);
  }, [data, year]);

  const months = useMemo(() => {
    if (!data) return {};

    if (year === "all") return data.months;

    const out: Record<string, number> = {};

    for (const k of Object.keys(data.months)) {
      if (k.startsWith(String(year))) {
        out[k] = data.months[k];
      }
    }

    return out;
  }, [data, year]);

  const total = points.reduce((s, p) => s + p[2], 0);

  return (
    <main className="atlas-page">
      <header className="atlas-hero">
        <div className="atlas-eyebrow">
          <span className="status-dot" />
          URBAN DATA INTELLIGENCE
        </div>

        <h1>RODENT ATLAS</h1>

        <p className="atlas-subtitle">
          Mapping the hidden patterns of urban rodent activity.
        </p>

        <p className="atlas-description">
          New York City · Official rodent-related 311 requests
        </p>
      </header>

      {err && <div className="atlas-error">{err}</div>}

      {!data && !err && (
        <div className="atlas-loading">
          <span className="loading-pulse" />
          Loading city intelligence...
        </div>
      )}

      {data && (
        <>
          <section className="atlas-stats">
            <div className="atlas-stat-card">
              <span className="stat-label">MAPPED REQUESTS</span>
              <strong>{total.toLocaleString("en-US")}</strong>
              <span className="stat-footnote">
                Records with usable coordinates
              </span>
            </div>

            <div className="atlas-stat-card">
              <span className="stat-label">TIME PERIOD</span>
              <strong>
                {year === "all" ? "2020–2026" : year}
              </strong>
              <span className="stat-footnote">
                2026 data is partial
              </span>
            </div>

            <div className="atlas-stat-card">
              <span className="stat-label">DATA SOURCE</span>
              <strong>NYC 311</strong>
              <span className="stat-footnote">
                Official public records
              </span>
            </div>
          </section>

          <section className="atlas-card">
            <div className="section-heading">
              <div>
                <span className="section-kicker">GEOGRAPHIC VIEW</span>
                <h2>Rodent report density</h2>
              </div>

              <span className="live-indicator">
                <span className="status-dot" />
                LIVE DATA VIEW
              </span>
            </div>

            <p className="atlas-note">
              Each location represents a grid cell containing one or more
              rodent-related requests. Heat indicates relative report
              concentration, not the number of rats.
            </p>

            <div className="year-control">
              <label htmlFor="year-filter">Filter by year</label>

              <select
                id="year-filter"
                value={String(year)}
                onChange={(e) =>
                  setYear(
                    e.target.value === "all"
                      ? "all"
                      : Number(e.target.value)
                  )
                }
              >
                <option value="all">All years (2020–2026)</option>

                {data.meta.years.map((y: number) => (
                  <option key={y} value={y}>
                    {y}{y === 2026 ? " (partial)" : ""}
                  </option>
                ))}
              </select>
            </div>

            <RatMap points={points} />
          </section>

          <section className="atlas-card">
            <MonthChart months={months} />
          </section>

          <DataTrust />
          <Methodology />

          <footer className="atlas-footer">
            <p>
              Source:{" "}
              <a href={data.meta.source_url} target="_blank" rel="noreferrer">
                NYC Open Data (erm2-nwe9)
              </a>
            </p>

            <p>
              Retrieved {data.meta.retrieved_at_utc}.
              Excluded for missing coordinates:{" "}
              {data.meta.records_without_coordinates_excluded_from_map.toLocaleString("en-US")}.
            </p>

            <p>
              RODENT ATLAS · Data transparency matters.
            </p>
          </footer>
        </>
      )}
    </main>
  );
}
