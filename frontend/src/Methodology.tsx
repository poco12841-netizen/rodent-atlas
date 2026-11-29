
const sections = [
  {
    title: "What is counted",
    text: "Each record represents one 311 service request in the NYC Open Data dataset erm2-nwe9 whose complaint type is Rodent. No records or coordinates are added, guessed or manually edited.",
  },
  {
    title: "Time coverage",
    text: "The current dataset covers 2020 onward. Earlier years belong to a separate NYC dataset and are not included here. The latest month may be incomplete.",
  },
  {
    title: "Geographic map",
    text: "Requests are grouped into grid cells of approximately 500 metres. Records without coordinates are excluded from the map and reported in Data Integrity. Heat represents relative request concentration, not rodent density.",
  },
  {
    title: "Request categories",
    text: "The data combines sightings, signs of rodents, conditions that may attract rodents and a small number of bites. These are different types of events. Their combined total is not a count of rats.",
  },
];

const biases = [
  "Population density and the number of people able to report",
  "Public awareness of the 311 reporting system",
  "Access to phone, web and mobile reporting channels",
  "Language access and local reporting habits",
  "Building management and neighborhood practices",
  "Changes in city response policies or request classifications",
  "Changes to the 311 system over time",
];

export default function Methodology() {
  return (
    <section className="atlas-card atlas-methodology">
      <div className="section-heading">
        <div>
          <span className="section-kicker">TRANSPARENCY</span>
          <h2>Methodology and limitations</h2>
        </div>
        <span className="method-tag">DOCUMENTED</span>
      </div>

      <div className="method-grid">
        {sections.map((section, index) => (
          <article className="method-item" key={section.title}>
            <span className="method-number">
              {String(index + 1).padStart(2, "0")}
            </span>
            <div>
              <h3>{section.title}</h3>
              <p>{section.text}</p>
            </div>
          </article>
        ))}
      </div>

      <div className="bias-panel">
        <span className="section-kicker">INTERPRETATION WARNING</span>
        <h3>Understanding reporting bias</h3>

        <p>
          311 complaints are not a direct measurement of rodent populations.
          A rise or fall in reports may reflect changes in reporting behavior
          rather than changes in rodent activity.
        </p>

        <ul>
          {biases.map((bias) => (
            <li key={bias}>{bias}</li>
          ))}
        </ul>
      </div>

      <p className="atlas-footnote">
        RODENT ATLAS presents public service-request data. It does not estimate
        the number of rats in New York City.
      </p>
    </section>
  );
}
