import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Heart, MapPin, Briefcase, Trash2, LoaderCircle } from "lucide-react";
import { apiRequest } from "../services/api";
import "./Favorites.css";

function Favorites() {
  const [favorites, setFavorites] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [removingId, setRemovingId] = useState(null);
  const [message, setMessage] = useState("");

  const fetchFavorites = async () => {
    try {
      setLoading(true);
      setError("");
      const data = await apiRequest("/api/favorites");
      setFavorites(data || []);
    } catch (err) {
      setError(err.message || "Unable to load your saved roommates.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const timer = window.setTimeout(() => {
      fetchFavorites();
    }, 0);

    return () => window.clearTimeout(timer);
  }, []);

  const removeFavorite = async (userId) => {
    setRemovingId(userId);
    setMessage("");

    try {
      await apiRequest(`/api/favorites/${userId}`, {
        method: "DELETE",
      });

      setFavorites((previous) =>
        previous.filter((item) => item.favorite_user_id !== userId)
      );
      setMessage("Roommate removed from your favorites.");
    } catch (err) {
      setMessage(err.message || "Unable to remove this favorite.");
    } finally {
      setRemovingId(null);
    }
  };

  return (
    <div className="favorites-page">
      <header className="favorites-header">
        <Link to="/dashboard" className="discover-logo">
          NIVORA<span>.</span>
        </Link>
        <Link to="/discover" className="back-dashboard">
          Discover Roommates
        </Link>
      </header>

      <main className="favorites-container">
        <div className="favorites-intro">
          <p className="discover-eyebrow">YOUR SHORTLIST</p>
          <h1>Saved Roommates</h1>
          <p>Keep track of people you'd love to connect with.</p>
        </div>

        {message && <p className="favorites-feedback">{message}</p>}

        {loading ? (
          <div className="favorites-state">
            <LoaderCircle className="favorites-spinner" size={25} />
            <p>Loading your saved roommates...</p>
          </div>
        ) : error ? (
          <div className="favorites-empty">
            <h2>Couldn't load your favorites</h2>
            <p>{error}</p>
            <button onClick={fetchFavorites}>Try Again</button>
          </div>
        ) : favorites.length === 0 ? (
          <div className="favorites-empty">
            <Heart size={42} />
            <h2>No saved roommates yet</h2>
            <p>
              When you find someone interesting, save their profile to
              revisit it here.
            </p>
            <Link to="/discover" className="favorites-discover-button">
              Explore Roommates
            </Link>
          </div>
        ) : (
          <div className="favorites-grid">
            {favorites.map((person) => (
              <article
                className="favorite-card"
                key={person.favorite_user_id}
              >
                <div className="favorite-card-top">
                  <div className="favorite-avatar">
                    {person.profile_photo_url ? (
                      <img
                        src={person.profile_photo_url}
                        alt={`${person.full_name}'s profile`}
                      />
                    ) : (
                      (person.full_name || "R")
                        .split(" ")
                        .filter(Boolean)
                        .slice(0, 2)
                        .map((part) => part[0].toUpperCase())
                        .join("")
                    )}
                  </div>

                  <button
                    type="button"
                    className="favorite-remove-button"
                    onClick={() => removeFavorite(person.favorite_user_id)}
                    disabled={removingId === person.favorite_user_id}
                    aria-label={`Remove ${person.full_name} from favorites`}
                    title="Remove from favorites"
                  >
                    {removingId === person.favorite_user_id
                      ? "..."
                      : <Trash2 size={18} />}
                  </button>
                </div>

                <h2>{person.full_name}</h2>

                <p className="favorite-occupation">
                  <Briefcase size={15} />
                  {person.occupation || "Occupation not specified"}
                </p>

                <p className="favorite-city">
                  <MapPin size={15} />
                  {person.city || "City not specified"}
                </p>

                {person.bio && (
                  <p className="favorite-bio">{person.bio}</p>
                )}

                <Link
                  to={`/roommates/${person.favorite_user_id}`}
                  className="favorite-view-button"
                >
                  View Full Profile
                </Link>
              </article>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}

export default Favorites;
