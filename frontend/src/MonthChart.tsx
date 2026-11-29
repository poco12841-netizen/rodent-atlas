
export default function MonthChart({
  months,
}: {
  months: Record<string, number>;
}) {
  const keys = Object.keys(months).sort();
  const max = Math.max(...keys.map((k) => months[k]), 1);
  const width = 900;
  const height = 220;
  const barWidth = width / Math.max(keys.length, 1);
  const last = keys[keys.length - 1];

  if (!keys.length) {
    return (
      <div className="atlas-chart">
        <h2>Monthly request activity</h2>
        <p className="atlas-note">No monthly data available.</p>
      </div>
    );
  }

  return (
    <div className="atlas-chart">
      <div className="section-heading">
        <div>
          <span className="section-kicker">TEMPORAL ANALYSIS</span>
          <h2>Monthly request activity</h2>
        </div>
        <span className="chart-peak">
          PEAK: {max.toLocaleString("en-US")}
        </span>
      </div>

      <p className="atlas-note">
        Monthly totals across all complaint types. Changes may reflect
        reporting behavior or 311 system changes, not only rodent activity.
      </p>

      <div className="atlas-chart-scroll">
        <svg
          viewBox={`0 0 ${width} ${height + 38}`}
          role="img"
          aria-label="Monthly rodent-related 311 request totals"
        >
          <defs>
            <linearGradient id="atlas-bar-gradient" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#c8ff00" />
              <stop offset="100%" stopColor="#00a6c7" />
            </linearGradient>
          </defs>

          {[0.25, 0.5, 0.75, 1].map((fraction) => {
            const y = height - height * fraction;
            return (
              <line
                key={fraction}
                x1="0"
                x2={width}
                y1={y}
                y2={y}
                stroke="#ffffff"
                strokeOpacity="0.08"
                strokeDasharray="4 6"
              />
            );
          })}

          {keys.map((key, index) => {
            const value = months[key];
            const barHeight = (value / max) * (height - 12);
            const x = index * barWidth + 2;
            const y = height - barHeight;

            return (
              <rect
                key={key}
                x={x}
                y={y}
                width={Math.max(barWidth - 4, 1)}
                height={barHeight}
                rx="3"
                fill={
                  key === last
                    ? "#c8ff00"
                    : "url(#atlas-bar-gradient)"
                }
                opacity={key === last ? 1 : 0.82}
              >
                <title>
                  {key}: {value.toLocaleString("en-US")} requests
                </title>
              </rect>
            );
          })}

          <text x="0" y={height + 24} fill="#8d9ba5" fontSize="13">
            {keys[0]}
          </text>

          <text
            x={width}
            y={height + 24}
            fill="#c8ff00"
            fontSize="13"
            textAnchor="end"
          >
            {last} · latest month
          </text>
        </svg>
      </div>
    </div>
  );
}
