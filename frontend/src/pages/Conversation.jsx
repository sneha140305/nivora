import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  Send,
  MessageCircle,
  LoaderCircle,
  CheckCheck,
} from "lucide-react";

import { useAuth } from "../context/useAuth";
import { apiRequest } from "../services/api";

import "./Conversation.css";

function formatLastSeen(date) {
  if (!date) return "Offline";

  const lastSeen = new Date(date);

  if (Number.isNaN(lastSeen.getTime())) return "Offline";

  const diffMinutes = Math.max(
    0,
    Math.floor((Date.now() - lastSeen.getTime()) / 60000)
  );

  if (diffMinutes < 1) return "Last seen just now";
  if (diffMinutes < 60) return `Last seen ${diffMinutes}m ago`;

  const hours = Math.floor(diffMinutes / 60);

  if (hours < 24) return `Last seen ${hours}h ago`;

  return `Last seen ${Math.floor(hours / 24)}d ago`;
}

function Conversation() {
  const { userId } = useParams();
  const { user } = useAuth();

  const [roommateName, setRoommateName] = useState("Your Roommate");
  const [roommatePhotoUrl, setRoommatePhotoUrl] = useState("");
  const [messages, setMessages] = useState([]);
  const [content, setContent] = useState("");
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [presence, setPresence] = useState(null);
  const [isRoommateTyping, setIsRoommateTyping] = useState(false);

  const bottomRef = useRef(null);
  const lastTypingUpdateRef = useRef(0);
  const typingActiveRef = useRef(false);

  const fetchMessages = useCallback(async () => {
    try {
      await apiRequest(`/api/messages/chat/${userId}/read`, {
        method: "PATCH",
      });

      const data = await apiRequest(`/api/messages/chat/${userId}`);

      setMessages(data);
      setError("");
    } catch (err) {
      setError(err.message || "Unable to load messages.");
    } finally {
      setLoading(false);
    }
  }, [userId]);

  const fetchPresence = useCallback(async () => {
    try {
      const data = await apiRequest(`/api/presence/${userId}`);
      setPresence(data);
    } catch {
      setPresence(null);
    }
  }, [userId]);

  const fetchTypingStatus = useCallback(async () => {
    try {
      const data = await apiRequest(
        `/api/messages/chat/${userId}/typing`
      );

      setIsRoommateTyping(data.is_typing);
    } catch {
      setIsRoommateTyping(false);
    }
  }, [userId]);

  const stopTyping = useCallback(async () => {
    if (!typingActiveRef.current) return;

    typingActiveRef.current = false;
    lastTypingUpdateRef.current = 0;

    try {
      await apiRequest(`/api/messages/chat/${userId}/typing`, {
        method: "DELETE",
      });
    } catch {
      // Backend expiry handles missed stop requests.
    }
  }, [userId]);

  useEffect(() => {
    let isMounted = true;

    const loadRoommate = async () => {
      try {
        const data = await apiRequest(`/api/matching/${userId}`);

        if (isMounted) {
          setRoommateName(data.full_name || "Your Roommate");
          setRoommatePhotoUrl(data.profile_photo_url || "");
        }
      } catch {
        if (isMounted) {
          setRoommateName("Your Roommate");
        }
      }
    };

    loadRoommate();

    return () => {
      isMounted = false;
    };
  }, [userId]);

  useEffect(() => {
    const timer = setTimeout(fetchMessages, 0);
    const interval = setInterval(fetchMessages, 5000);

    return () => {
      clearTimeout(timer);
      clearInterval(interval);
    };
  }, [fetchMessages]);

  useEffect(() => {
    const timer = setTimeout(fetchPresence, 0);
    const interval = setInterval(fetchPresence, 30000);

    return () => {
      clearTimeout(timer);
      clearInterval(interval);
    };
  }, [fetchPresence]);

  useEffect(() => {
    const timer = setTimeout(fetchTypingStatus, 0);
    const interval = setInterval(fetchTypingStatus, 2000);

    return () => {
      clearTimeout(timer);
      clearInterval(interval);
    };
  }, [fetchTypingStatus]);

  useEffect(() => {
    return () => {
      if (typingActiveRef.current) {
        apiRequest(`/api/messages/chat/${userId}/typing`, {
          method: "DELETE",
        }).catch(() => {
          // Backend expiry handles missed stop requests.
        });
      }
    };
  }, [userId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: "smooth",
      block: "end",
    });
  }, [messages]);

  const formatTime = (date) => {
    if (!date) return "";

    return new Date(date).toLocaleTimeString("en-IN", {
      hour: "numeric",
      minute: "2-digit",
    });
  };

  const handleContentChange = (event) => {
    const value = event.target.value;
    setContent(value);

    if (!value.trim()) {
      stopTyping();
      return;
    }

    const now = Date.now();

    if (now - lastTypingUpdateRef.current >= 2000) {
      lastTypingUpdateRef.current = now;
      typingActiveRef.current = true;

      apiRequest(`/api/messages/chat/${userId}/typing`, {
        method: "POST",
      }).catch(() => {
        // Typing indicators should not interrupt message composition.
      });
    }
  };

  const handleSend = async (event) => {
    event.preventDefault();

    const messageContent = content.trim();

    if (!messageContent || sending) return;

    try {
      setSending(true);
      setError("");

      await apiRequest(`/api/messages/chat/${userId}`, {
        method: "POST",
        body: JSON.stringify({
          content: messageContent,
        }),
      });

      setContent("");
      await stopTyping();
      await fetchMessages();
    } catch (err) {
      setError(err.message || "Unable to send message.");
    } finally {
      setSending(false);
    }
  };

  const handleKeyDown = (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      handleSend(event);
    }
  };

  return (
    <div className="conversation-page">
      <header className="conversation-header">
        <Link to="/messages" className="conversation-back">
          <ArrowLeft size={19} />
        </Link>

        <div className="conversation-user-avatar">
          {roommatePhotoUrl ? (
            <img
              src={roommatePhotoUrl}
              alt={roommateName}
            />
          ) : (
            roommateName.charAt(0).toUpperCase()
          )}
        </div>

        <div className="conversation-user-info">
          <h2>{roommateName}</h2>

          <span
            className={`conversation-presence ${
              presence?.is_online ? "is-online" : "is-offline"
            }`}
          >
            {presence?.is_online && (
              <span className="conversation-online-dot" />
            )}

            {presence === null
              ? "Checking status..."
              : presence.is_online
                ? "Online"
                : formatLastSeen(presence.last_seen_at)}
          </span>

          {isRoommateTyping && (
            <span className="conversation-typing">
              {roommateName} is typing...
            </span>
          )}
        </div>

        <MessageCircle
          size={22}
          className="conversation-header-icon"
        />
      </header>

      <main className="conversation-main">
        <div className="conversation-intro">
          <div className="conversation-intro-icon">
            <MessageCircle size={25} />
          </div>

          <h3>Your space to connect.</h3>

          <p>
            Start a conversation and get to know your potential
            roommate better.
          </p>
        </div>

        {error && (
          <div className="conversation-error">
            {error}
          </div>
        )}

        <div className="conversation-messages">
          {loading ? (
            <div className="conversation-loading">
              <LoaderCircle size={25} className="conversation-spinner" />
              Loading messages...
            </div>
          ) : messages.length === 0 ? (
            <div className="conversation-empty">
              <p>No messages yet.</p>
              <span>Say hello and start your conversation!</span>
            </div>
          ) : (
            messages.map((message) => {
              const isOwnMessage =
                Number(message.sender_id) === Number(user?.id);

              return (
                <div
                  key={message.id}
                  className={`message-row ${
                    isOwnMessage ? "message-own" : "message-received"
                  }`}
                >
                  <div className="message-bubble">
                    <p>{message.content}</p>

                    <div className="message-meta">
                      <span>{formatTime(message.created_at)}</span>

                      {isOwnMessage && (
                        <span
                          className={`message-read-status ${
                            message.read_at ? "message-seen" : ""
                          }`}
                        >
                          <CheckCheck size={14} />
                          {message.read_at ? "Seen" : "Sent"}
                        </span>
                      )}
                    </div>
                  </div>
                </div>
              );
            })
          )}

          <div ref={bottomRef} />
        </div>
      </main>

      <form className="conversation-composer" onSubmit={handleSend}>
        <div className="conversation-input-wrapper">
          <textarea
            value={content}
            onChange={handleContentChange}
            onKeyDown={handleKeyDown}
            onBlur={stopTyping}
            placeholder="Write a message..."
            maxLength={2000}
            rows={1}
            aria-label="Write a message"
          />

          <span>{content.length}/2000</span>
        </div>

        <button
          type="submit"
          className="conversation-send"
          disabled={!content.trim() || sending}
          aria-label="Send message"
        >
          {sending ? (
            <LoaderCircle size={20} className="conversation-spinner" />
          ) : (
            <Send size={19} />
          )}
        </button>
      </form>
    </div>
  );
}

export default Conversation;