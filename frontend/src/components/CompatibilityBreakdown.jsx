import "./CompatibilityBreakdown.css";

const labels = {
  sleep: "Sleep Schedule",
  cleanliness: "Cleanliness",
  noise: "Noise Tolerance",
  budget: "Budget",
  work_schedule: "Work Schedule",
  social: "Social Lifestyle",
  guests: "Guest Frequency",
  food: "Food Preference",
  pets: "Pet Preference",
};

function getStatus(score) {
  if (score == null) {
    return { label: "Not available", className: "score-unavailable" };
  }

  if (score >= 80) {
    return { label: "Strong match", className: "score-strong" };
  }

  if (score >= 50) {
    return { label: "Moderate", className: "score-moderate" };
  }

  return { label: "Potential conflict", className: "score-conflict" };
}

function CompatibilityBreakdown({
  score,
  categoryScores = {},
  categoryWeights = {},
  compact = false,
}) {
  const categories = Object.entries(categoryScores);

  return (
    <div className={`compatibility-breakdown-card ${compact ? "compact" : ""}`}>
      <div className="breakdown-overall">
        <div>
          <p className="breakdown-eyebrow">OVERALL COMPATIBILITY</p>
          <h3>Your lifestyle match</h3>
        </div>

        <strong className="breakdown-overall-score">
          {score == null ? "N/A" : `${Math.round(score)}%`}
        </strong>
      </div>

      <p className="breakdown-description">
        Each category contributes to your overall score according to its
        importance. Missing information is excluded from the calculation.
      </p>

      <div className="breakdown-category-list">
        {categories.map(([category, value]) => {
          const status = getStatus(value);
          const weight = categoryWeights[category];

          return (
            <div className="breakdown-category" key={category}>
              <div className="breakdown-category-heading">
                <div>
                  <strong>{labels[category] || category}</strong>
                  <span className="breakdown-weight">
                    Weight: {weight ?? "—"}%
                  </span>
                </div>

                <strong className="breakdown-score-value">
                  {value == null ? "N/A" : `${Math.round(value)}%`}
                </strong>
              </div>

              <div className="breakdown-progress">
                <div
                  className={`breakdown-progress-fill ${status.className}`}
                  style={{
                    width: `${Math.max(0, Math.min(100, value ?? 0))}%`,
                  }}
                />
              </div>

              <span className={`breakdown-status ${status.className}`}>
                {status.label}
              </span>
            </div>
          );
        })}
      </div>

      <div className="breakdown-legend">
        <span className="score-strong">● Strong match: 80–100%</span>
        <span className="score-moderate">● Moderate: 50–79%</span>
        <span className="score-conflict">● Potential conflict: 0–49%</span>
      </div>
    </div>
  );
}

export default CompatibilityBreakdown;