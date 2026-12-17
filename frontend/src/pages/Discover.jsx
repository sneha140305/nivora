import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { apiRequest } from "../services/api";
import "./Discover.css";
import "./DiscoverFilters.css";
import CompatibilityBreakdown from "../components/CompatibilityBreakdown";

const factorLabels = {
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

const initialFilters = {
  sleep: "",
  food: "",
  cleanliness: "",
  noise: "",
  workSchedule: "",
  social: "",
  guests: "",
  pets: "",
  budgetMin: "",
  budgetMax: "",
  minCompatibility: "",
  sort: "high",
};

const filterOptions = {
  food: [
    ["vegetarian", "Vegetarian"],
    ["non_vegetarian", "Non-vegetarian"],
    ["vegan", "Vegan"],
    ["eggetarian", "Eggetarian"],
    ["no_preference", "No preference"],
  ],
  cleanliness: [
    ["very_clean", "Very clean"],
    ["moderate", "Moderate"],
    ["relaxed", "Relaxed"],
  ],
  noise: [
    ["low", "Low"],
    ["medium", "Medium"],
    ["high", "High"],
  ],
  workSchedule: [
    ["day_shift", "Day shift"],
    ["night_shift", "Night shift"],
    ["flexible", "Flexible"],
    ["remote", "Remote"],
    ["not_applicable", "Not applicable"],
  ],
  social: [
    ["introvert", "Introvert"],
    ["balanced", "Balanced"],
    ["extrovert", "Extrovert"],
  ],
  guests: [
    ["rarely", "Rarely"],
    ["sometimes", "Sometimes"],
    ["frequently", "Frequently"],
  ],
};

function Discover() {
  const navigate = useNavigate();

  const [matches, setMatches] = useState([]);
  const [totalMatches, setTotalMatches] = useState(0);
  const [city, setCity] = useState("");
  const [searchCity, setSearchCity] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filters, setFilters] = useState(initialFilters);

  const [connectionStatuses, setConnectionStatuses] = useState({});
  const [connectingId, setConnectingId] = useState(null);
  const [connectionMessages, setConnectionMessages] = useState({});

  const [favoriteIds, setFavoriteIds] = useState([]);
  const [favoriteBusyId, setFavoriteBusyId] = useState(null);
  const [favoriteMessages, setFavoriteMessages] = useState({});

  // Roommate comparison state
  const [selectedForComparison, setSelectedForComparison] = useState([]);
  const [comparisonMessage, setComparisonMessage] = useState("");

  const fetchMatches = useCallback(async (selectedCity, selectedFilters) => {
    setLoading(true);
    setError("");

    try {
      const params = new URLSearchParams();

      if (selectedCity.trim()) {
        params.set("city", selectedCity.trim());
      }

      const queryMapping = {
        sleep: "sleep_time",
        food: "food_preference",
        cleanliness: "cleanliness_level",
        noise: "noise_tolerance",
        workSchedule: "work_schedule",
        social: "social_level",
        guests: "guest_frequency",
        budgetMin: "budget_min",
        budgetMax: "budget_max",
        minCompatibility: "min_compatibility",
        sort: "sort",
      };

      Object.entries(queryMapping).forEach(([filterKey, queryKey]) => {
        const value = selectedFilters[filterKey];

        if (value !== "") {
          params.set(queryKey, value);
        }
      });

      if (selectedFilters.pets !== "") {
        params.set("pets_allowed", selectedFilters.pets);
      }

      const queryString = params.toString();
      const endpoint = queryString
        ? `/api/matching/?${queryString}`
        : "/api/matching/";

      const data = await apiRequest(endpoint);

      setMatches(data.matches || []);
      setTotalMatches(data.total_matches || 0);
    } catch (err) {
      setMatches([]);
      setTotalMatches(0);
      setError(err.message || "Unable to load roommate matches.");
    } finally {
      setLoading(false);
    }
  }, []);

  const fetchConnectionStatuses = async () => {
    try {
      const [sent, received] = await Promise.all([
        apiRequest("/api/connections/sent"),
        apiRequest("/api/connections/received"),
      ]);

      const statuses = {};

      const priority = {
        rejected: 1,
        pending: 2,
        incoming: 3,
        accepted: 4,
      };

      const addStatus = (userId, status) => {
        const existing = statuses[userId];

        if (!existing || priority[status] > priority[existing]) {
          statuses[userId] = status;
        }
      };

      sent.forEach((request) => {
        addStatus(request.user.id, request.status);
      });

      received.forEach((request) => {
        addStatus(
          request.user.id,
          request.status === "pending" ? "incoming" : request.status
        );
      });

      setConnectionStatuses(statuses);
    } catch (err) {
      console.error("Unable to load connection statuses:", err);
    }
  };

  const fetchFavorites = async () => {
    try {
      const data = await apiRequest("/api/favorites");
      setFavoriteIds(
        (data || []).map((favorite) => Number(favorite.favorite_user_id))
      );
    } catch (err) {
      console.error("Unable to load favorites:", err);
    }
  };

  useEffect(() => {
    const timer = window.setTimeout(() => {
      fetchMatches(searchCity, filters);
    }, 300);

    return () => window.clearTimeout(timer);
  }, [searchCity, filters, fetchMatches]);

  useEffect(() => {
    fetchConnectionStatuses();
    fetchFavorites();
  }, []);

  const handleSearch = (event) => {
    event.preventDefault();
    setSearchCity(city.trim());
  };

  const handleConnect = async (userId) => {
    setConnectingId(userId);

    setConnectionMessages((previous) => ({
      ...previous,
      [userId]: "",
    }));

    try {
      await apiRequest("/api/connections/", {
        method: "POST",
        body: JSON.stringify({
          receiver_id: userId,
        }),
      });

      setConnectionStatuses((previous) => ({
        ...previous,
        [userId]: "pending",
      }));

      setConnectionMessages((previous) => ({
        ...previous,
        [userId]: "Connection request sent successfully!",
      }));
    } catch (err) {
      setConnectionMessages((previous) => ({
        ...previous,
        [userId]: err.message || "Unable to send connection request.",
      }));

      await fetchConnectionStatuses();
    } finally {
      setConnectingId(null);
    }
  };

  const handleFavoriteToggle = async (userId) => {
    const isFavorite = favoriteIds.includes(Number(userId));

    setFavoriteBusyId(userId);
    setFavoriteMessages((previous) => ({
      ...previous,
      [userId]: "",
    }));

    try {
      if (isFavorite) {
        await apiRequest(`/api/favorites/${userId}`, {
          method: "DELETE",
        });

        setFavoriteIds((previous) =>
          previous.filter((id) => id !== Number(userId))
        );

        setFavoriteMessages((previous) => ({
          ...previous,
          [userId]: "Removed from Saved Roommates.",
        }));
      } else {
        await apiRequest(`/api/favorites/${userId}`, {
          method: "POST",
        });

        setFavoriteIds((previous) => [...previous, Number(userId)]);

        setFavoriteMessages((previous) => ({
          ...previous,
          [userId]: "Added to Saved Roommates!",
        }));
      }
    } catch (err) {
      setFavoriteMessages((previous) => ({
        ...previous,
        [userId]: err.message || "Unable to update favorites.",
      }));
    } finally {
      setFavoriteBusyId(null);
    }
  };

  // Add or remove a roommate from comparison
  const handleToggleComparison = (match) => {
    const userId = Number(match.user_id);

    if (selectedForComparison.includes(userId)) {
      setSelectedForComparison((previous) =>
        previous.filter((id) => id !== userId)
      );
      setComparisonMessage("");
      return;
    }

    if (selectedForComparison.length >= 2) {
      setComparisonMessage(
        "You can compare up to two roommates. Remove one to choose another."
      );
      return;
    }

    setSelectedForComparison((previous) => [...previous, userId]);
    setComparisonMessage("");
  };

  // Navigate to the comparison page
  const handleCompareNow = () => {
    if (selectedForComparison.length !== 2) return;

    navigate(
      `/compare?first=${selectedForComparison[0]}&second=${selectedForComparison[1]}`
    );
  };

  const handleClearComparison = () => {
    setSelectedForComparison([]);
    setComparisonMessage("");
  };

  const updateFilter = (key, value) => {
    setFilters((previous) => ({
      ...previous,
      [key]: value,
    }));
  };

  const clearFilters = () => {
    setFilters(initialFilters);
  };

  const activeFilterCount = Object.entries(filters).filter(
    ([key, value]) => key !== "sort" && value !== ""
  ).length;

  const renderSelect = (id, label, filterKey, options, placeholder) => (
    <div className="filter-field">
      <label htmlFor={id}>{label}</label>
      <select
        id={id}
        value={filters[filterKey]}
        onChange={(event) => updateFilter(filterKey, event.target.value)}
      >
        <option value="">{placeholder}</option>
        {options.map(([value, text]) => (
          <option key={value} value={value}>
            {text}
          </option>
        ))}
      </select>
    </div>
  );

  const filteredMatches = useMemo(() => matches, [matches]);

  const renderConnectionButton = (userId) => {
    const status = connectionStatuses[userId];
    const isConnecting = connectingId === userId;

    if (status === "accepted") {
      return (
        <button className="quick-connect-button connected" disabled>
          ✓ Connected
        </button>
      );
    }

    if (status === "pending") {
      return (
        <button className="quick-connect-button pending" disabled>
          ◷ Request Pending
        </button>
      );
    }

    if (status === "incoming") {
      return (
        <Link to="/connections" className="quick-connect-button incoming">
          Respond in Connections →
        </Link>
      );
    }

    return (
      <button
        className="quick-connect-button"
        onClick={() => handleConnect(userId)}
        disabled={isConnecting}
      >
        {isConnecting
          ? "Sending..."
          : status === "rejected"
            ? "↻ Connect Again"
            : "+ Quick Connect"}
      </button>
    );
  };

  return (
    <div className="discover-page">
      <header className="discover-header">
        <Link to="/dashboard" className="discover-logo">
          NIVORA<span>.</span>
        </Link>

        <Link to="/dashboard" className="back-dashboard">
          ← Dashboard
        </Link>
      </header>

      <main className="discover-container">
        <section className="discover-intro">
          <p className="discover-eyebrow">FIND YOUR RHYTHM</p>
          <h1>Discover your next roommate.</h1>
          <p>
            Find people whose everyday habits and lifestyle align with yours.
          </p>
        </section>

        <form className="discover-search" onSubmit={handleSearch}>
          <div className="search-input-wrapper">
            <label htmlFor="city-search">Search by city</label>
            <input
              id="city-search"
              type="text"
              placeholder="Enter a city, e.g. Indore"
              value={city}
              onChange={(event) => setCity(event.target.value)}
            />
          </div>

          <button
            type="submit"
            className="discover-search-button"
            disabled={loading}
          >
            {loading ? "Searching..." : "Find Roommates"}
          </button>
        </form>

        <section className="discover-filters">
          <div className="filters-heading">
            <div>
              <p className="discover-eyebrow">REFINE YOUR SEARCH</p>
              <h2>Find your ideal match</h2>
              <p>Filter roommates by the lifestyle that matters to you.</p>
            </div>

            <button
              type="button"
              className="clear-filters-button"
              onClick={clearFilters}
              disabled={activeFilterCount === 0 && filters.sort === "high"}
            >
              Clear filters
              {activeFilterCount > 0 && <span>{activeFilterCount}</span>}
            </button>
          </div>

          <div className="filters-grid">
            <div className="filter-field">
              <label htmlFor="sleep-filter">Sleep schedule</label>
              <input
                id="sleep-filter"
                type="time"
                value={filters.sleep}
                onChange={(event) => updateFilter("sleep", event.target.value)}
              />
            </div>

            {renderSelect(
              "food-filter",
              "Food preference",
              "food",
              filterOptions.food,
              "Any preference"
            )}

            {renderSelect(
              "cleanliness-filter",
              "Cleanliness",
              "cleanliness",
              filterOptions.cleanliness,
              "Any level"
            )}

            {renderSelect(
              "noise-filter",
              "Noise tolerance",
              "noise",
              filterOptions.noise,
              "Any level"
            )}

            {renderSelect(
              "work-filter",
              "Work schedule",
              "workSchedule",
              filterOptions.workSchedule,
              "Any schedule"
            )}

            {renderSelect(
              "social-filter",
              "Social lifestyle",
              "social",
              filterOptions.social,
              "Any lifestyle"
            )}

            {renderSelect(
              "guests-filter",
              "Guest frequency",
              "guests",
              filterOptions.guests,
              "Any frequency"
            )}

            {renderSelect(
              "pets-filter",
              "Pets allowed",
              "pets",
              [
                ["true", "Pets allowed"],
                ["false", "Pets not allowed"],
              ],
              "No preference"
            )}

            <div className="filter-field">
              <label htmlFor="budget-min">Minimum monthly budget (₹)</label>
              <input
                id="budget-min"
                type="number"
                min="0"
                placeholder="e.g. 3000"
                value={filters.budgetMin}
                onChange={(event) =>
                  updateFilter("budgetMin", event.target.value)
                }
              />
            </div>

            <div className="filter-field">
              <label htmlFor="budget-max">Maximum monthly budget (₹)</label>
              <input
                id="budget-max"
                type="number"
                min="0"
                placeholder="e.g. 10000"
                value={filters.budgetMax}
                onChange={(event) =>
                  updateFilter("budgetMax", event.target.value)
                }
              />
            </div>

            <div className="filter-field">
              <label htmlFor="compatibility-filter">
                Minimum compatibility (%)
              </label>
              <input
                id="compatibility-filter"
                type="number"
                min="0"
                max="100"
                placeholder="e.g. 70"
                value={filters.minCompatibility}
                onChange={(event) =>
                  updateFilter("minCompatibility", event.target.value)
                }
              />
            </div>

            <div className="filter-field">
              <label htmlFor="sort-filter">Sort by compatibility</label>
              <select
                id="sort-filter"
                value={filters.sort}
                onChange={(event) => updateFilter("sort", event.target.value)}
              >
                <option value="high">Highest match first</option>
                <option value="low">Lowest match first</option>
              </select>
            </div>
          </div>
        </section>

        <section className="matches-section">
          <div className="matches-heading">
            <div>
              <p className="discover-eyebrow">YOUR COMPATIBILITY</p>
              <h2>
                {loading
                  ? "Finding matches..."
                  : `${filteredMatches.length} Roommate${
                      filteredMatches.length === 1 ? "" : "s"
                    } Found`}
              </h2>

              {!loading && (
                <p className="filter-result-count">
                  Showing {filteredMatches.length} of {totalMatches} matches
                </p>
              )}
            </div>

            {searchCity && <span className="city-tag">{searchCity}</span>}
          </div>

          {loading && (
            <div className="discover-message">
              <div className="loading-spinner" />
              <p>Finding people who match your lifestyle...</p>
            </div>
          )}

          {!loading && error && (
            <div className="discover-empty">
              <h3>Unable to load roommate matches.</h3>
              <p>{error}</p>
              <Link to="/profile" className="discover-action">
                View My Profile
              </Link>
            </div>
          )}

          {!loading && !error && matches.length === 0 && (
            <div className="discover-empty">
              <div className="empty-icon">⌂</div>
              <h3>No matches found yet.</h3>
              <p>
                We couldn't find roommates matching this search. Try changing
                your city or adjusting your filters.
              </p>

              {(searchCity || activeFilterCount > 0) && (
                <button
                  className="discover-action"
                  onClick={() => {
                    setCity("");
                    setSearchCity("");
                    clearFilters();
                  }}
                >
                  Clear search and filters
                </button>
              )}
            </div>
          )}

          {!loading && !error && filteredMatches.length > 0 && (
            <div className="roommate-grid">
              {filteredMatches.map((match) => {
                const isSelected = selectedForComparison.includes(
                  Number(match.user_id)
                );

                return (
                  <article className="roommate-card" key={match.user_id}>
                    <div className="roommate-card-top">
                      <div className="roommate-avatar">
                        {match.profile_photo_url ? (
                          <img
                            src={match.profile_photo_url}
                            alt={`${match.full_name}'s profile`}
                          />
                        ) : (
                          <span>
                            {(match.full_name || "Roommate")
                              .split(" ")
                              .filter(Boolean)
                              .slice(0, 2)
                              .map((part) => part[0].toUpperCase())
                              .join("")}
                          </span>
                        )}
                      </div>

                      <div className="roommate-identity">
                        <h3>{match.full_name}</h3>
                        <p>
                          {match.occupation || "Occupation not specified"}
                        </p>
                      </div>

                      <div className="compatibility-score">
                        <strong>
                          {Math.round(match.compatibility_score)}%
                        </strong>
                        <span>Match</span>
                      </div>
                    </div>

                    <div className="roommate-location">
                      <span>⌖</span>
                      {match.city || "City not specified"}
                    </div>

                    {match.bio && (
                      <p className="roommate-bio">{match.bio}</p>
                    )}

                    <div className="roommate-details">
                      {match.budget_min != null &&
                        match.budget_max != null && (
                          <div>
                            <span>Monthly Budget</span>
                            <strong>
                              ₹{match.budget_min.toLocaleString("en-IN")} – ₹
                              {match.budget_max.toLocaleString("en-IN")}
                            </strong>
                          </div>
                        )}

                      {match.sleep_time && (
                        <div>
                          <span>Sleep Time</span>
                          <strong>{match.sleep_time}</strong>
                        </div>
                      )}
                    </div>

                    <p className="match-message">{match.message}</p>

                    <details className="compatibility-breakdown">
                      <summary>View compatibility breakdown</summary>
                      <div className="breakdown-content">
                        <CompatibilityBreakdown
                          score={match.compatibility_score}
                          categoryScores={match.category_scores}
                          categoryWeights={match.category_weights}
                          compact
                        />
                      </div>
                    </details>

                    {match.matched_factors?.length > 0 && (
                      <div className="factor-group">
                        <h4>Things in common</h4>
                        <div className="factor-tags">
                          {match.matched_factors.map((factor) => (
                            <span className="match-tag" key={factor}>
                              ✓ {factorLabels[factor] || factor}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}

                    {match.conflict_factors?.length > 0 && (
                      <div className="factor-group">
                        <h4>Potential differences</h4>
                        <div className="factor-tags">
                          {match.conflict_factors.map((factor) => (
                            <span className="conflict-tag" key={factor}>
                              {factorLabels[factor] || factor}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}

                    <div className="quick-connect-section">
                      <button
                        type="button"
                        className={`favorite-toggle-button ${
                          favoriteIds.includes(Number(match.user_id))
                            ? "saved"
                            : ""
                        }`}
                        onClick={() => handleFavoriteToggle(match.user_id)}
                        disabled={favoriteBusyId === match.user_id}
                      >
                        {favoriteBusyId === match.user_id
                          ? "Saving..."
                          : favoriteIds.includes(Number(match.user_id))
                            ? "♥ Saved"
                            : "♡ Save Roommate"}
                      </button>

                      {favoriteMessages[match.user_id] && (
                        <p className="favorite-inline-message">
                          {favoriteMessages[match.user_id]}
                        </p>
                      )}

                      {renderConnectionButton(match.user_id)}

                      {connectionMessages[match.user_id] && (
                        <p className="quick-connect-message">
                          {connectionMessages[match.user_id]}
                        </p>
                      )}
                    </div>

                    <Link
                      to={`/roommates/${match.user_id}`}
                      className="discover-action"
                    >
                      View Full Profile →
                    </Link>

                    <button
                      type="button"
                      className={`compare-select-button ${
                        isSelected ? "selected" : ""
                      }`}
                      onClick={() => handleToggleComparison(match)}
                      aria-pressed={isSelected}
                    >
                      {isSelected ? "✓ Selected for Comparison" : "+ Compare"}
                    </button>
                  </article>
                );
              })}
            </div>
          )}
        </section>
      </main>

      {/* Floating roommate comparison bar */}
      {selectedForComparison.length > 0 && (
        <div className="comparison-floating-bar">
          <div className="comparison-floating-info">
            <strong>
              {selectedForComparison.length} of 2 roommates selected
            </strong>

            <span>
              {selectedForComparison
                .map((id) => {
                  const roommate = matches.find(
                    (match) => Number(match.user_id) === id
                  );

                  return roommate?.full_name || "Selected roommate";
                })
                .join(" vs ")}
            </span>

            {comparisonMessage && (
              <small className="comparison-message">
                {comparisonMessage}
              </small>
            )}
          </div>

          <div className="comparison-floating-actions">
            <button
              type="button"
              onClick={handleClearComparison}
              className="comparison-clear-button"
            >
              Clear
            </button>

            <button
              type="button"
              onClick={handleCompareNow}
              disabled={selectedForComparison.length !== 2}
              className="comparison-now-button"
            >
              Compare Now →
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default Discover;