import { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { apiRequest } from "../services/api";
import "./Auth.css";

function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");
    setSuccess("");

    if (!email.trim()) {
      setError("Please enter your email address.");
      return;
    }

    setLoading(true);

    try {
      const response = await apiRequest("/api/auth/forgot-password", {
        method: "POST",
        body: JSON.stringify({ email: email.trim() }),
      });

      setSuccess(response.message);
    } catch (err) {
      setError(err.message || "Something went wrong. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-page">
      <section className="auth-visual">
        <Link to="/" className="auth-brand">
          nivora<span>.</span>
        </Link>

        <div className="auth-visual-content">
          <h1>
            A fresh start.
            <br />
            <span>One step away.</span>
          </h1>
          <p>
            Forgot your password? Don't worry. We'll help you
            get back to finding your perfect living match.
          </p>
        </div>

        <div className="auth-visual-footer">
          Better compatibility. Happier shared living.
        </div>
      </section>

      <section className="auth-form-side">
        <div className="auth-form-container">
          <Link to="/login" className="auth-back">
            <ArrowLeft size={17} />
            Back to login
          </Link>

          <div className="auth-heading">
            <h2>Forgot password?</h2>
            <p>
              Enter your registered email address and we'll
              send you a password reset link.
            </p>
          </div>

          {error && (
            <div className="auth-error" role="alert">
              {error}
            </div>
          )}

          {success && (
            <div className="auth-success" role="status">
              {success}
            </div>
          )}

          <form className="auth-form" onSubmit={handleSubmit}>
            <div className="auth-field">
              <label htmlFor="email">Email address</label>

              <input
                id="email"
                type="email"
                placeholder="you@example.com"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                autoComplete="email"
                required
                disabled={loading || Boolean(success)}
              />
            </div>

            <button
              type="submit"
              className="auth-submit"
              disabled={loading || Boolean(success)}
            >
              {loading ? "Sending..." : "Send reset link"}
            </button>
          </form>

          <p className="auth-switch">
            Remember your password? <Link to="/login">Log in</Link>
          </p>
        </div>
      </section>
    </div>
  );
}

export default ForgotPassword;