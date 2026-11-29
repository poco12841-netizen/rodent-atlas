
import { useEffect, useState } from "react";

type Report = {
  retrieved_at_utc: string;
  total_records: number;
  duplicate_unique_keys: number;
  missing_coordinates: number;
  coordinates_outside_nyc_box: number;
  missing_created_date: number;
  closed_before_created: number;
  earliest_created: string;
  latest_created: string;
  by_descriptor: [string, number][];
};

const pct = (a: number, b: number) =>
  (b > 0 ? (a / b) * 100 : 0).toFixed(2) + "%";

export default function DataTrust() {
  const [report, setReport] = useState<Report | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    fetch("/data/nyc_report.json")
      .then((response) => {
        if (!response.ok) throw new Error("Report unavailable");
        return response.json();
      })
      .then(setReport)
      .catch(() => setError("Validation report not available."));
  }, []);

  if (error) {
    return (
      <section className="atlas-card">
        <h2>Data integrity report</h2>
        <p className="atlas-note">{error}</p>
      </section>
    );
  }

  if (!report) return null;

  const total = report.total_records;

  const rows: [string, string, string][] = [
    [
      "Records checked",
      total.toLocaleString("en-US"),
      "Total downloaded records",
    ],
    [
      "Coordinate completeness",
      pct(total - report.missing_coordinates, total),
      "Records with coordinates / total records",
    ],
    [
      "Missing coordinates",
      report.missing_coordinates.toLocaleString("en-US"),
      "Excluded from the map",
    ],
    [
      "Duplicate IDs",
      report.duplicate_unique_keys.toLocaleString("en-US"),
      "Records sharing a unique key",
    ],
    [
      "Outside NYC bounding box",
      report.coordinates_outside_nyc_box.toLocaleString("en-US"),
      "Coordinates outside the defined NYC area",
    ],
    [
      "Missing created date",
      report.missing_created_date.toLocaleString("en-US"),
      "Records without a creation date",
    ],
    [
      "Closed before created",
      report.closed_before_created.toLocaleString("en-US"),
      "Flagged for review, not deleted",
    ],
  ];

  return (
    <section className="atlas-card atlas-trust">
      <div className="section-heading">
        <div>
          <span className="section-kicker">QUALITY CONTROL</span>
          <h2>Data integrity report</h2>
        </div>

        <span className="trust-status">
          <span className="status-dot" />
          VALIDATION METRICS
        </span>
      </div>

      <p className="atlas-note">
        Period {report.earliest_created.slice(0, 10)} to{" "}
        {report.latest_created.slice(0, 10)}. Checked{" "}
        {report.retrieved_at_utc.slice(0, 10)}. Indicators are reported
        separately; no combined quality score is calculated.
      </p>

      <div className="trust-grid">
        {rows.map(([label, value, detail]) => (
          <div className="trust-metric" key={label}>
            <span className="trust-label">{label}</span>
            <strong>{value}</strong>
            <span className="trust-detail">{detail}</span>
          </div>
        ))}
      </div>

      <div className="descriptor-section">
        <h3>Request types in the dataset</h3>

        {report.by_descriptor.map(([descriptor, count]) => (
          <div className="descriptor-row" key={descriptor}>
            <span>{descriptor}</span>
            <strong>
              {count.toLocaleString("en-US")}
              <small> ({pct(count, total)})</small>
            </strong>
          </div>
        ))}
      </div>

      <p className="atlas-footnote">
        The dataset includes sightings, signs and conditions related to
        rodents. These are different events and must not be interpreted as
        a direct count of rats.
      </p>
    </section>
  );
}
