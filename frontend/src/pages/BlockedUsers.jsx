import { useCallback, useEffect, useState } from "react";
import {
  ArrowLeft,
  ShieldBan,
  MapPin,
  CalendarDays,
  LoaderCircle,
  RefreshCw,
  UserRound,
  ShieldCheck,
} from "lucide-react";
import { Link } from "react-router-dom";

import { apiRequest } from "../services/api";
import "./BlockedUsers.css";

function BlockedUsers() {
  const [blockedUsers, setBlockedUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [actionId, setActionId] = useState(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  // Fetch blocked users when the page loads
  useEffect(() => {
    let isMounted = true;

    const loadBlockedUsers = async () => {
      try {
        const data = await apiRequest("/api/safety/blocked");

        if (isMounted) {
          setBlockedUsers(data);
          setError("");
        }
      } catch (err) {
        if (isMounted) {
          setError(err.message || "Unable to load blocked users.");
        }
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    };

    loadBlockedUsers();

    return () => {
      isMounted = false;
    };
  }, []);

  // Refresh blocked users
  const fetchBlockedUsers = useCallback(async () => {
    try {
      setLoading(true);
      setError("");
      setSuccess("");

      const data = await apiRequest("/api/safety/blocked");
      setBlockedUsers(data);
    } catch (err) {
      setError(err.message || "Unable to load blocked users.");
    } finally {
      setLoading(false);
    }
  }, []);

  // Format block date
  const formatDate = (date) => {
    if (!date) return "Date unavailable";

    return new Date(date).toLocaleDateString("en-IN", {
      day: "numeric",
      month: "short",
      year: "numeric",
    });
  };

  // Unblock a user
  const handleUnblock = async (blockedUser) => {
    const confirmed = window.confirm(
      `Are you sure you want to unblock ${
        blockedUser.blocked_user_name || "this user"
      }?`
    );

    if (!confirmed) return;

    try {
      setActionId(blockedUser.id);
      setError("");
      setSuccess("");

      await apiRequest(
        `/api/safety/block/${blockedUser.blocked_id}`,
        { method: "DELETE" }
      );

      setBlockedUsers((previous) =>
        previous.filter((user) => user.id !== blockedUser.id)
      );

      setSuccess(
        `${blockedUser.blocked_user_name || "User"} has been unblocked successfully.`
      );
    } catch (err) {
      setError(err.message || "Unable to unblock this user.");
    } finally {
      setActionId(null);
    }
  };

  return (
    <div className="blocked-page">
      <div className="blocked-container">
        {/* Header */}
        <div className="blocked-header">
          <Link to="/dashboard" className="blocked-back">
            <ArrowLeft size={18} />
            Back to Dashboard
          </Link>

          <div className="blocked-heading">
            <div className="blocked-heading-icon">
              <ShieldBan size={28} />
            </div>

            <div>
              <h1>Blocked Users</h1>
              <p>Manage the people you have blocked on NIVORA.</p>
            </div>
          </div>

          <div className="blocked-header-actions">
            <span className="blocked-count">
              {blockedUsers.length}{" "}
              {blockedUsers.length === 1 ? "User" : "Users"}
            </span>

            <button
              type="button"
              className="blocked-refresh"
              onClick={fetchBlockedUsers}
              disabled={loading}
            >
              <RefreshCw
                size={17}
                className={loading ? "blocked-spinning" : ""}
              />
              Refresh
            </button>
          </div>
        </div>

        {/* Error Message */}
        {error && (
          <div className="blocked-alert blocked-error">
            {error}
          </div>
        )}

        {/* Success Message */}
        {success && (
          <div className="blocked-alert blocked-success">
            {success}
          </div>
        )}

        {/* Loading */}
        {loading ? (
          <div className="blocked-state">
            <LoaderCircle size={34} className="blocked-spinning" />
            <p>Loading blocked users...</p>
          </div>
        ) : blockedUsers.length === 0 ? (
          /* Empty State */
          <div className="blocked-empty">
            <div className="blocked-empty-icon">
              <ShieldCheck size={42} />
            </div>

            <h2>No Blocked Users</h2>

            <p>
              You haven't blocked anyone yet. Users you block will appear
              here, and you can unblock them whenever you want.
            </p>

            <Link to="/discover" className="blocked-discover-link">
              Discover Roommates
            </Link>
          </div>
        ) : (
          /* Blocked Users Grid */
          <div className="blocked-grid">
            {blockedUsers.map((user) => (
              <div className="blocked-card" key={user.id}>
                <div className="blocked-card-header">
                  <div className="blocked-avatar">
                    {user.blocked_user_profile_photo_url ? (
                      <img
                        src={user.blocked_user_profile_photo_url}
                        alt={user.blocked_user_name || "Blocked user"}
                      />
                    ) : (
                      <UserRound size={34} />
                    )}
                  </div>

                  <div className="blocked-user-info">
                    <h3>
                      {user.blocked_user_name || "NIVORA User"}
                    </h3>

                    {user.blocked_user_city && (
                      <p className="blocked-detail">
                        <MapPin size={15} />
                        {user.blocked_user_city}
                      </p>
                    )}
                  </div>
                </div>

                <div className="blocked-card-footer">
                  <div className="blocked-date">
                    <CalendarDays size={15} />
                    <span>Blocked on {formatDate(user.created_at)}</span>
                  </div>

                  <button
                    type="button"
                    className="blocked-unblock-btn"
                    onClick={() => handleUnblock(user)}
                    disabled={actionId === user.id}
                  >
                    {actionId === user.id ? (
                      <>
                        <LoaderCircle
                          size={16}
                          className="blocked-spinning"
                        />
                        Unblocking...
                      </>
                    ) : (
                      <>
                        <ShieldCheck size={16} />
                        Unblock User
                      </>
                    )}
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default BlockedUsers;