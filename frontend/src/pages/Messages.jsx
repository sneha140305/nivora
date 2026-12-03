import { useCallback, useEffect, useState } from "react";
import {
  ArrowLeft,
  MessageCircle,
  RefreshCw,
  LoaderCircle,
  Inbox,
  Clock3,
  Handshake,
} from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { apiRequest } from "../services/api";
import "./Messages.css";

function formatLastSeen(date) {
  if (!date) return "Offline";

  const lastSeen = new Date(date);
  const diffMinutes = Math.max(
    0,
    Math.floor((Date.now() - lastSeen.getTime()) / 60000)
  );

  if (Number.isNaN(lastSeen.getTime())) return "Offline";
  if (diffMinutes < 1) return "Last seen just now";
  if (diffMinutes < 60) return `Last seen ${diffMinutes}m ago`;

  const hours = Math.floor(diffMinutes / 60);

  if (hours < 24) return `Last seen ${hours}h ago`;

  return `Last seen ${Math.floor(hours / 24)}d ago`;
}

function Messages() {
  const navigate = useNavigate();

  const [conversations, setConversations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchConversations = useCallback(async () => {
    try {
      setError("");
      const data = await apiRequest("/api/messages/conversations");
      setConversations(data);
    } catch (err) {
      setError(err.message || "Unable to load your conversations.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchConversations();
    }, 0);

    return () => clearTimeout(timer);
  }, [fetchConversations]);

  const formatTime = (date) => {
    if (!date) return "";

    const messageDate = new Date(date);
    const today = new Date();

    if (messageDate.toDateString() === today.toDateString()) {
      return messageDate.toLocaleTimeString("en-IN", {
        hour: "numeric",
        minute: "2-digit",
      });
    }

    return messageDate.toLocaleDateString("en-IN", {
      day: "numeric",
      month: "short",
    });
  };

  return (
    <div className="messages-page">
      <header className="messages-header">
        <Link to="/dashboard" className="messages-back">
          <ArrowLeft size={18} />
          Back to Dashboard
        </Link>

        <div className="messages-heading">
          <div className="messages-heading-icon">
            <MessageCircle size={27} />
          </div>

          <div>
            <span>STAY CONNECTED</span>
            <h1>Your Messages</h1>
            <p>Good conversations make great roommate experiences.</p>
          </div>
        </div>
      </header>

      <main className="messages-content">
        <div className="messages-list-heading">
          <div>
            <h2>Conversations</h2>
            <p>Chat with roommates you've connected with.</p>
          </div>

          <button
            className="messages-refresh"
            onClick={fetchConversations}
            disabled={loading}
          >
            <RefreshCw size={16} />
            Refresh
          </button>
        </div>

        {error && <div className="messages-alert">{error}</div>}

        {loading ? (
          <div className="messages-state">
            <LoaderCircle size={28} className="messages-spinner" />
            <p>Loading your conversations...</p>
          </div>
        ) : conversations.length === 0 ? (
          <div className="messages-empty">
            <div className="messages-empty-icon">
              <Inbox size={32} />
            </div>

            <h3>No connections yet</h3>

            <p>
              Once you accept or receive an accepted connection, your
              roommates will appear here. Start a conversation whenever
              you're ready!
            </p>

            <Link to="/connections" className="messages-primary-button">
              <Handshake size={17} />
              View My Connections
            </Link>
          </div>
        ) : (
          <div className="messages-list">
            {conversations.map((conversation) => {
              const hasMessages = Boolean(conversation.last_message);

              return (
                <button
                  className="conversation-card"
                  key={conversation.user_id}
                  onClick={() =>
                    navigate(`/messages/${conversation.user_id}`)
                  }
                >
                  <div className="conversation-avatar">
                    {conversation.profile_photo_url ? (
                      <img
                        src={conversation.profile_photo_url}
                        alt={conversation.full_name}
                      />
                    ) : (
                      conversation.full_name?.charAt(0)?.toUpperCase() || "?"
                    )}
                  </div>

                  <div className="conversation-details">
                    <div className="conversation-top">
                      <div className="conversation-name-status">
                        <h3>{conversation.full_name}</h3>
                        
                        <span
                          className={`conversation-presence ${
                            conversation.is_online ? "is-online" : "is-offline"
                          }`}
                        >
                          {conversation.is_online && (
                            <span className="conversation-presence-dot" />
                          )}

                          {conversation.is_online
                            ? "Online"
                            : formatLastSeen(conversation.last_seen_at)}
                        </span>
                       </div>

                        {hasMessages && (
                          <span className="conversation-time">
                            <Clock3 size={13} />
                            {formatTime(conversation.last_message_at)}
                          </span>
                        )}
                      </div>

                    <div className="conversation-bottom">
                      <p>
                        {hasMessages
                          ? conversation.last_message
                          : "No messages yet — say hello!"}
                      </p>

                      {conversation.unread_count > 0 && (
                        <span className="conversation-unread">
                          {conversation.unread_count}
                        </span>
                      )}
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        )}
      </main>
    </div>
  );
}

export default Messages;