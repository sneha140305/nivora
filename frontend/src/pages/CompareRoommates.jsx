import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { apiRequest } from "../services/api";
import "./CompareRoommates.css";

const comparisonFields = [
  { key: "city", label: "City" },
  { key: "occupation", label: "Occupation" },
  { key: "budget", label: "Monthly budget" },
  { key: "sleep_time", label: "Sleep time" },
  { key: "wake_time", label: "Wake-up time" },
  { key: "work_schedule", label: "Work schedule" },
  { key: "cleanliness_level", label: "Cleanliness" },
  { key: "noise_tolerance", label: "Noise tolerance" },
  { key: "social_level", label: "Social lifestyle" },
  { key: "guest_frequency", label: "Guest frequency" },
  { key: "food_preference", label: "Food preference" },
  { key: "pets_allowed", label: "Pets allowed" },
];

const categoryLabels = {
  sleep: "Sleep compatibility",
  cleanliness: "Cleanliness compatibility",
  noise: "Noise compatibility",
  budget: "Budget compatibility",
  work_schedule: "Work schedule compatibility",
  social: "Social lifestyle compatibility",
  guests: "Guest compatibility",
  food: "Food preference compatibility",
  pets: "Pet compatibility",
};

function formatValue(value) {
  if (value === null || value === undefined || value === "") {
    return "Not specified";
  }

  if (typeof value === "boolean") {
    return value ? "Yes" : "No";
  }

  return String(value)
    .replaceAll("_", " ")
    .replace(/\b\w/g, (character) => character.toUpperCase());
}

function formatBudget(roommate) {
  const { budget_min: min, budget_max: max } = roommate;

  if (min == null && max == null) return "Not specified";
  if (min == null) return `Up to ₹${max}`;
  if (max == null) return `From ₹${min}`;

  return `₹${min} – ₹${max}`;
}

function getFieldValue(roommate, key) {
  if (key === "budget") return formatBudget(roommate);
  return formatValue(roommate[key]);
}

function RoommateColumn({ roommate, position, highestScore }) {
  return (
    <div className="comparison-roommate">
      <div className="comparison-profile">
        {roommate.profile_photo_url ? (
          <img
            src={roommate.profile_photo_url}
            alt={roommate.full_name}
            className="comparison-avatar"
          />
        ) : (
          <div className="comparison-avatar comparison-avatar-placeholder">
            {roommate.full_name?.charAt(0)?.toUpperCase() || "?"}
          </div>
        )}

        <h2>{roommate.full_name}</h2>
        <p>{roommate.occupation || "Occupation not specified"}</p>
        <span className="comparison-city">
          {roommate.city || "City not specified"}
        </span>
      </div>

      <div className={`comparison-score ${highestScore ? "highest-score" : ""}`}>
        <span className="score-number">
          {roommate.compatibility_score ?? "—"}
          {roommate.compatibility_score != null ? "%" : ""}
        </span>
        <span className="score-caption">Match with your lifestyle</span>
        {highestScore && (
          <span className="best-match-label">Higher overall match</span>
        )}
      </div>

      <div className="comparison-details">
        {comparisonFields.map((field) => (
          <div className="comparison-value" key={field.key}>
            <span className="mobile-field-label">{field.label}</span>
            <span>{getFieldValue(roommate, field.key)}</span>
          </div>
        ))}

        <div className="comparison-value comparison-bio">
          <span className="mobile-field-label">About</span>
          <span>{roommate.bio || "Not specified"}</span>
        </div>
      </div>

      <Link
        to={`/roommates/${roommate.user_id}`}
        className="comparison-profile-link"
      >
        View full profile
      </Link>

      <span className="comparison-position">{position}</span>
    </div>
  );
}

export default function CompareRoommates() {
  const [searchParams] = useSearchParams();
  const firstId = searchParams.get("first");
  const secondId = searchParams.get("second");

  const [roommates, setRoommates] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;

    async function loadRoommates() {
      const first = Number(firstId);
      const second = Number(secondId);

      if (
        !firstId ||
        !secondId ||
        !Number.isSafeInteger(first) ||
        !Number.isSafeInteger(second) ||
        first <= 0 ||
        second <= 0 ||
        first === second
      ) {
        setError("Please select two different roommates to compare.");
        setLoading(false);
        return;
      }

      try {
        setLoading(true);
        setError("");

        const [firstRoommate, secondRoommate] = await Promise.all([
          apiRequest(`/api/matching/${first}`),
          apiRequest(`/api/matching/${second}`),
        ]);

        if (!cancelled) {
          setRoommates([firstRoommate, secondRoommate]);
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err?.message || "Unable to load roommate details. Please try again."
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    loadRoommates();

    return () => {
      cancelled = true;
    };
  }, [firstId, secondId]);

  if (loading) {
    return (
      <main className="compare-page">
        <div className="compare-status">Loading roommate comparison...</div>
      </main>
    );
  }

  if (error || roommates.length !== 2) {
    return (
      <main className="compare-page">
        <div className="compare-status compare-error">
          <h2>Unable to compare roommates</h2>
          <p>{error || "The selected roommate details are unavailable."}</p>
          <Link to="/discover" className="compare-back-button">
            Back to Discover
          </Link>
        </div>
      </main>
    );
  }

  const [firstRoommate, secondRoommate] = roommates;
  const firstScore = firstRoommate.compatibility_score;
  const secondScore = secondRoommate.compatibility_score;
  const highestScore =
    firstScore != null && secondScore != null && firstScore !== secondScore
      ? Math.max(firstScore, secondScore)
      : null;

  const firstCategories = firstRoommate.category_scores || {};
  const secondCategories = secondRoommate.category_scores || {};

  const categories = Object.keys(categoryLabels);

  return (
    <main className="compare-page">
      <header className="compare-header">
        <Link to="/discover" className="compare-back-link">
          ← Back to Discover
        </Link>
        <p className="compare-eyebrow">MAKE AN INFORMED CHOICE</p>
        <h1>Compare Roommates</h1>
        <p>
          Explore lifestyle preferences and compatibility before making your
          decision.
        </p>
      </header>

      <div className="comparison-notice">
        Compatibility scores show how each person matches <strong>your
        lifestyle</strong>. They do not measure compatibility between the two
        selected roommates.
      </div>

      <section className="comparison-grid">
        <div className="comparison-label-column">
          <div className="comparison-label-heading">Lifestyle details</div>
          <div className="comparison-label-score">Overall match</div>
          {comparisonFields.map((field) => (
            <div className="comparison-label" key={field.key}>
              {field.label}
            </div>
          ))}
          <div className="comparison-label">About</div>
        </div>

        <RoommateColumn
          roommate={firstRoommate}
          position="Option 1"
          highestScore={highestScore === firstScore}
        />

        <RoommateColumn
          roommate={secondRoommate}
          position="Option 2"
          highestScore={highestScore === secondScore}
        />
      </section>

      <section className="category-comparison">
        <h2>Compatibility breakdown</h2>
        <p>How each roommate aligns with your preferences in each category.</p>

        {categories.map((category) => {
          const firstValue = firstCategories[category];
          const secondValue = secondCategories[category];

          return (
            <div className="category-comparison-row" key={category}>
              <span>{categoryLabels[category]}</span>
              <strong>{firstValue == null ? "—" : `${firstValue}%`}</strong>
              <strong>{secondValue == null ? "—" : `${secondValue}%`}</strong>
            </div>
          );
        })}
      </section>

      <div className="compare-footer">
        <Link to="/discover" className="compare-back-button">
          Explore more roommates
        </Link>
      </div>
    </main>
  );
}