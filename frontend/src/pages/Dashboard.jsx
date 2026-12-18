import { useEffect, useState } from "react";
import {
  Home,
  Users,
  UserRound,
  Settings,
  LogOut,
  Moon,
  Sun,
  Heart,
  Sparkles,
  ArrowRight,
  ClipboardList,
  LoaderCircle,
  Handshake,
  MessageCircle,
  Bell,
  ShieldBan,
  Eye,
  Trash2,
  Clock3,
  BadgeCheck,
  CheckCircle2,
  Circle,
} from "lucide-react";
import { useNavigate } from "react-router-dom";

import { useAuth } from "../context/useAuth";
import { apiRequest } from "../services/api";

import "./Dashboard.css";

function Dashboard() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [profileError, setProfileError] = useState("");
  const [unreadCount, setUnreadCount] = useState(0);

  const [accountDetails, setAccountDetails] = useState(null);
  const [accountLoading, setAccountLoading] = useState(true);

  const [recentlyViewed, setRecentlyViewed] = useState([]);
  const [recentLoading, setRecentLoading] = useState(true);
  const [recentError, setRecentError] = useState("");
  const [clearingHistory, setClearingHistory] = useState(false);

  const [recommendations, setRecommendations] = useState([]);
  const [recommendationsLoading, setRecommendationsLoading] =
    useState(true);
  const [recommendationsError, setRecommendationsError] = useState("");

  useEffect(() => {
    const fetchProfile = async () => {
      try {
        const data = await apiRequest("/api/profile/");
        setProfile(data);
      } catch (error) {
        setProfileError(error.message);
      } finally {
        setLoading(false);
      }
    };

    fetchProfile();
  }, []);

  useEffect(() => {
    const fetchAccountDetails = async () => {
      try {
        const data = await apiRequest("/api/auth/me");
        setAccountDetails(data);
      } catch {
        // Keep the dashboard usable if account details cannot be loaded.
      } finally {
        setAccountLoading(false);
      }
    };

    fetchAccountDetails();
  }, []);

  useEffect(() => {
    const fetchUnreadCount = async () => {
      try {
        const data = await apiRequest("/api/notifications/unread-count");
        setUnreadCount(data.unread_count ?? 0);
      } catch {
        // Keep the dashboard usable if notifications cannot be loaded.
      }
    };

    const initialTimer = setTimeout(fetchUnreadCount, 0);
    const interval = setInterval(fetchUnreadCount, 30000);

    return () => {
      clearTimeout(initialTimer);
      clearInterval(interval);
    };
  }, []);

  useEffect(() => {
    const fetchRecentlyViewed = async () => {
      try {
        const data = await apiRequest("/api/recently-viewed/");
        setRecentlyViewed(data);
      } catch (error) {
        setRecentError(error.message);
      } finally {
        setRecentLoading(false);
      }
    };

    fetchRecentlyViewed();
  }, []);

  useEffect(() => {
    const fetchRecommendations = async () => {
      try {
        const data = await apiRequest(
          "/api/matching/recommendations?limit=6"
        );
        setRecommendations(data.matches ?? []);
      } catch (error) {
        setRecommendationsError(error.message);
      } finally {
        setRecommendationsLoading(false);
      }
    };

    fetchRecommendations();
  }, []);

  const handleLogout = () => {
    logout();
    navigate("/login", { replace: true });
  };

  const handleClearHistory = async () => {
    const confirmed = window.confirm(
      "Are you sure you want to clear your recently viewed history?"
    );

    if (!confirmed) return;

    try {
      setClearingHistory(true);
      setRecentError("");

      await apiRequest("/api/recently-viewed/", {
        method: "DELETE",
      });

      setRecentlyViewed([]);
    } catch (error) {
      setRecentError(error.message);
    } finally {
      setClearingHistory(false);
    }
  };

  const lifestyleItems = [
    {
      label: "Sleep schedule",
      value: profile?.sleep_time || "Not added",
      icon: Moon,
    },
    {
      label: "Wake-up time",
      value: profile?.wake_time || "Not added",
      icon: Sun,
    },
    {
      label: "Cleanliness",
      value: profile?.cleanliness_level || "Not added",
      icon: Sparkles,
    },
    {
      label: "Food preference",
      value: profile?.food_preference || "Not added",
      icon: Heart,
    },
  ];

  // Profile completion checklist
  const completionFields = [
    {
      label: "Profile photo",
      completed: Boolean(
        accountDetails?.profile_photo_url || user?.profile_photo_url
      ),
    },
    {
      label: "City",
      completed: Boolean(profile?.city?.trim()),
    },
    {
      label: "Occupation",
      completed: Boolean(profile?.occupation),
    },
    {
      label: "Bio",
      completed: Boolean(profile?.bio?.trim()),
    },
    {
      label: "Monthly budget",
      completed:
        profile?.budget_min !== null &&
        profile?.budget_min !== undefined &&
        profile?.budget_max !== null &&
        profile?.budget_max !== undefined,
    },
    {
      label: "Sleep schedule",
      completed: Boolean(profile?.sleep_time),
    },
    {
      label: "Wake-up time",
      completed: Boolean(profile?.wake_time),
    },
    {
      label: "Work schedule",
      completed: Boolean(profile?.work_schedule),
    },
    {
      label: "Cleanliness preference",
      completed: Boolean(profile?.cleanliness_level),
    },
    {
      label: "Noise tolerance",
      completed: Boolean(profile?.noise_tolerance),
    },
    {
      label: "Food preference",
      completed: Boolean(profile?.food_preference),
    },
    {
      label: "Social level",
      completed: Boolean(profile?.social_level),
    },
    {
      label: "Guest frequency",
      completed: Boolean(profile?.guest_frequency),
    },
    {
      label: "Pet preference",
      completed:
        profile?.pets_allowed !== null &&
        profile?.pets_allowed !== undefined,
    },
  ];

  const completedFields = completionFields.filter(
    (field) => field.completed
  ).length;

  const completionPercentage = Math.round(
    (completedFields / completionFields.length) * 100
  );

  const missingFields = completionFields.filter(
    (field) => !field.completed
  );

  const emailVerified = accountDetails?.email_verified;

  return (
    <div className="dashboard-layout">
      <aside className="dashboard-sidebar">
        <a href="/" className="dashboard-brand">
          nivora<span>.</span>
        </a>

        <p className="sidebar-label">MENU</p>

        <nav className="sidebar-nav">
          <a href="/dashboard" className="sidebar-link active">
            <Home size={19} />
            Overview
          </a>

          <a href="#profile" className="sidebar-link">
            <UserRound size={19} />
            My Profile
          </a>

          <a href="#discover" className="sidebar-link">
            <Users size={19} />
            Discover Roommates
          </a>

          <a href="/connections" className="sidebar-link">
            <Handshake size={19} />
            My Connections
          </a>

          <button
            type="button"
            className="sidebar-link"
            onClick={() => navigate("/favorites")}
          >
            <Heart size={19} />
            Saved Roommates
          </button>

          <button
            type="button"
            className="sidebar-link"
            onClick={() => navigate("/messages")}
          >
            <MessageCircle size={19} />
            Messages
          </button>

          <button
            type="button"
            className="sidebar-link"
            onClick={() => navigate("/notifications")}
          >
            <Bell size={19} />
            Notifications

            {unreadCount > 0 && (
              <span className="sidebar-notification-badge">
                {unreadCount > 99 ? "99+" : unreadCount}
              </span>
            )}
          </button>

          <button
            type="button"
            className="sidebar-link"
            onClick={() => navigate("/blocked-users")}
          >
            <ShieldBan size={19} />
            Blocked Users
          </button>

          <a href="#settings" className="sidebar-link">
            <Settings size={19} />
            Settings
          </a>
        </nav>

        <button className="sidebar-logout" onClick={handleLogout}>
          <LogOut size={18} />
          Logout
        </button>
      </aside>

      <main className="dashboard-main">
        <header className="dashboard-header">
          <div>
            <span className="dashboard-eyebrow">
              YOUR PERSONAL SPACE
            </span>

            <h1>
              Welcome back, {user?.full_name?.split(" ")[0]}!
            </h1>

            <p>Let's find a living space that feels like home.</p>
          </div>

          <div className="dashboard-header-actions">
            <button
              type="button"
              className="dashboard-notification-button"
              onClick={() => navigate("/notifications")}
              aria-label={`Notifications, ${unreadCount} unread`}
            >
              <Bell size={22} />

              {unreadCount > 0 && (
                <span className="dashboard-notification-badge">
                  {unreadCount > 99 ? "99+" : unreadCount}
                </span>
              )}
            </button>

            <div className="dashboard-avatar">
              {user?.profile_photo_url ? (
                <img
                  src={user.profile_photo_url}
                  alt={user.full_name}
                />
              ) : (
                user?.full_name?.charAt(0)?.toUpperCase()
              )}
            </div>
          </div>
        </header>

        <section className="dashboard-banner">
          <div>
            <span>YOUR NEXT CHAPTER STARTS HERE</span>

            <h2>Find someone who matches your rhythm.</h2>

            <p>
              Great shared living starts with compatible lifestyles.
              Complete your profile to discover your matches.
            </p>

            <a href="#profile" className="dashboard-primary-button">
              Complete your profile <ArrowRight size={17} />
            </a>
          </div>

          <div className="banner-icon">
            <Heart size={65} />
          </div>
        </section>

        {/* Profile Completion and Email Verification */}
        <section className="profile-progress-card">
          <div className="profile-progress-header">
            <div>
              <span className="dashboard-eyebrow">
                PROFILE COMPLETENESS
              </span>

              <h2>Build your NIVORA profile</h2>

              <p>
                A complete profile helps us find roommates who match
                your lifestyle.
              </p>
            </div>

            <div className="profile-progress-percentage">
              {completionPercentage}%
            </div>
          </div>

          <div
            className="profile-progress-track"
            role="progressbar"
            aria-valuenow={completionPercentage}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-label="Profile completion"
          >
            <div
              className="profile-progress-fill"
              style={{ width: `${completionPercentage}%` }}
            />
          </div>

          <p className="profile-progress-count">
            {completedFields} of {completionFields.length} profile
            details completed
          </p>

          {missingFields.length > 0 ? (
            <div className="profile-missing-fields">
              <h3>Complete these details</h3>

              <div className="profile-missing-list">
                {missingFields.map((field) => (
                  <div
                    className="profile-missing-item"
                    key={field.label}
                  >
                    <Circle size={16} />
                    <span>{field.label}</span>
                  </div>
                ))}
              </div>

              <button
                type="button"
                className="dashboard-primary-button"
                onClick={() => navigate("/profile")}
              >
                Complete profile <ArrowRight size={16} />
              </button>
            </div>
          ) : (
            <div className="profile-complete-message">
              <CheckCircle2 size={20} />
              <span>
                Your lifestyle profile is complete. Great job!
              </span>
            </div>
          )}

          <div className="profile-verification-status">
            {accountLoading ? (
              <div className="verification-pending">
                <LoaderCircle size={18} className="dashboard-spinner" />
                Checking email verification...
              </div>
            ) : emailVerified === true ? (
              <div className="verification-verified">
                <BadgeCheck size={19} />
                <span>Email address verified</span>
              </div>
            ) : emailVerified === false ? (
              <div className="verification-unverified">
                <Circle size={18} />
                <span>Email address not verified</span>
              </div>
            ) : (
              <div className="verification-pending">
                <Circle size={18} />
                <span>Email verification status unavailable</span>
              </div>
            )}
          </div>
        </section>

        <section className="dashboard-section" id="profile">
          <div className="dashboard-section-heading">
            <div>
              <span>YOUR PROFILE</span>
              <h2>Lifestyle overview</h2>
            </div>

            <button
              className="dashboard-text-button"
              onClick={() => navigate("/profile")}
            >
              Edit profile <ArrowRight size={16} />
            </button>
          </div>

          {loading ? (
            <div className="dashboard-message">
              <LoaderCircle className="dashboard-spinner" size={22} />
              Loading your lifestyle profile...
            </div>
          ) : profile ? (
            <div className="lifestyle-grid">
              {lifestyleItems.map((item) => {
                const Icon = item.icon;

                return (
                  <article className="lifestyle-card" key={item.label}>
                    <div className="lifestyle-icon">
                      <Icon size={21} />
                    </div>

                    <span>{item.label}</span>
                    <strong>{item.value}</strong>
                  </article>
                );
              })}
            </div>
          ) : (
            <div className="profile-empty">
              <div className="lifestyle-icon">
                <ClipboardList size={24} />
              </div>

              <h3>Your lifestyle profile is waiting!</h3>

              <p>
                {profileError ||
                  "Tell us about your daily habits and preferences."}
              </p>

              <button
                className="dashboard-primary-button"
                onClick={() => navigate("/profile")}
              >
                Create your profile <ArrowRight size={17} />
              </button>
            </div>
          )}
        </section>

        {/* Recommended Roommates */}
        <section className="dashboard-section" id="recommendations">
          <div className="dashboard-section-heading">
            <div>
              <span>HANDPICKED FOR YOUR LIFESTYLE</span>
              <h2>Recommended for you</h2>
            </div>

            <button
              className="dashboard-text-button"
              onClick={() => navigate("/discover")}
            >
              Explore all <ArrowRight size={16} />
            </button>
          </div>

          {recommendationsLoading ? (
            <div className="dashboard-message">
              <LoaderCircle className="dashboard-spinner" size={22} />
              Finding your best roommate matches...
            </div>
          ) : recommendationsError ? (
            <div className="recommendations-empty">
              <p>{recommendationsError}</p>
              <button
                className="dashboard-primary-button"
                onClick={() => navigate("/profile")}
              >
                Check your profile <ArrowRight size={16} />
              </button>
            </div>
          ) : recommendations.length === 0 ? (
            <div className="recommendations-empty">
              <div className="recommendations-empty-icon">
                <Sparkles size={27} />
              </div>

              <h3>Your matches are waiting to be discovered</h3>

              <p>
                Complete your lifestyle profile and explore more
                roommates to find compatible people.
              </p>

              <button
                className="dashboard-primary-button"
                onClick={() => navigate("/discover")}
              >
                Discover roommates <ArrowRight size={16} />
              </button>
            </div>
          ) : (
            <div className="recommendations-grid">
              {recommendations.map((roommate) => (
                <article
                  className="recommendation-card"
                  key={roommate.user_id}
                  onClick={() =>
                    navigate(`/roommates/${roommate.user_id}`)
                  }
                >
                  <div className="recommendation-card-top">
                    <div className="recommendation-avatar">
                      {roommate.profile_photo_url ? (
                        <img
                          src={roommate.profile_photo_url}
                          alt={roommate.full_name}
                        />
                      ) : (
                        roommate.full_name?.charAt(0)?.toUpperCase()
                      )}
                    </div>

                    <div className="recommendation-score">
                      <Sparkles size={14} />
                      {Math.round(roommate.compatibility_score)}% match
                    </div>
                  </div>

                  <h3>{roommate.full_name}</h3>

                  <p className="recommendation-location">
                    {roommate.city || "Location not added"}
                  </p>

                  <p className="recommendation-occupation">
                    {roommate.occupation || "Occupation not added"}
                  </p>

                  <div className="recommendation-budget">
                    <span>Monthly budget</span>
                    <strong>
                      ₹{roommate.budget_min ?? "—"} – ₹
                      {roommate.budget_max ?? "—"}
                    </strong>
                  </div>

                  <button
                    type="button"
                    className="recommendation-view-button"
                    onClick={(event) => {
                      event.stopPropagation();
                      navigate(`/roommates/${roommate.user_id}`);
                    }}
                  >
                    View profile <ArrowRight size={15} />
                  </button>
                </article>
              ))}
            </div>
          )}
        </section>

        <section className="dashboard-section" id="discover">
          <div className="dashboard-section-heading">
            <div>
              <span>FIND YOUR PEOPLE</span>
              <h2>Discover roommates</h2>
            </div>
          </div>

          <div className="discover-card">
            <div className="discover-icon">
              <Users size={30} />
            </div>

            <div>
              <h3>Your next compatible roommate is out there.</h3>

              <p>
                Explore people whose routines, habits and lifestyle
                preferences align with yours.
              </p>
            </div>

            <button
              className="dashboard-primary-button"
              onClick={() => navigate("/discover")}
            >
              Discover matches <ArrowRight size={17} />
            </button>
          </div>
        </section>

        <section className="dashboard-section">
          <div className="dashboard-section-heading">
            <div>
              <span>YOUR ACTIVITY</span>
              <h2>Recently viewed</h2>
            </div>

            {recentlyViewed.length > 0 && (
              <button
                type="button"
                className="dashboard-text-button"
                onClick={handleClearHistory}
                disabled={clearingHistory}
              >
                <Trash2 size={15} />
                {clearingHistory ? "Clearing..." : "Clear history"}
              </button>
            )}
          </div>

          {recentLoading ? (
            <div className="dashboard-message">
              <LoaderCircle className="dashboard-spinner" size={22} />
              Loading recently viewed roommates...
            </div>
          ) : recentError ? (
            <div className="recently-viewed-empty">
              <p>{recentError}</p>
            </div>
          ) : recentlyViewed.length === 0 ? (
            <div className="recently-viewed-empty">
              <div className="recently-viewed-empty-icon">
                <Eye size={27} />
              </div>

              <h3>No recently viewed profiles</h3>

              <p>
                Roommate profiles you visit will appear here,
                so you can easily find them again.
              </p>

              <button
                className="dashboard-primary-button"
                onClick={() => navigate("/discover")}
              >
                Explore roommates <ArrowRight size={16} />
              </button>
            </div>
          ) : (
            <div className="recently-viewed-grid">
              {recentlyViewed.map((roommate) => (
                <article
                  className="recently-viewed-card"
                  key={roommate.user_id}
                  onClick={() =>
                    navigate(`/roommates/${roommate.user_id}`)
                  }
                  onKeyDown={(event) => {
                    if (event.key === "Enter" || event.key === " ") {
                      event.preventDefault();
                      navigate(`/roommates/${roommate.user_id}`);
                    }
                  }}
                  role="button"
                  tabIndex={0}
                >
                  <div className="recently-viewed-avatar">
                    {roommate.profile_photo_url ? (
                      <img
                        src={roommate.profile_photo_url}
                        alt={roommate.full_name}
                      />
                    ) : (
                      roommate.full_name?.charAt(0)?.toUpperCase()
                    )}
                  </div>

                  <div className="recently-viewed-info">
                    <h3>{roommate.full_name}</h3>

                    <p>{roommate.city || "Location not added"}</p>

                    <span>
                      {roommate.occupation || "Occupation not added"}
                    </span>

                    <small>
                      <Clock3 size={12} />
                      {new Date(roommate.viewed_at).toLocaleDateString(
                        "en-IN",
                        {
                          day: "numeric",
                          month: "short",
                        }
                      )}
                    </small>
                  </div>

                  <ArrowRight
                    className="recently-viewed-arrow"
                    size={19}
                  />
                </article>
              ))}
            </div>
          )}
        </section>

        <footer className="dashboard-footer">
          Find your rhythm. Find your people.
          <span>© 2026 NIVORA</span>
        </footer>
      </main>
    </div>
  );
}

export default Dashboard;