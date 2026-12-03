import { useEffect, useState } from "react";

import { AuthContext } from "./auth-context";
import { apiRequest } from "../services/api";

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const verifySession = async () => {
      const token = localStorage.getItem("nivora_token");

      if (!token) {
        setLoading(false);
        return;
      }

      try {
        const currentUser = await apiRequest("/api/auth/me");
        setUser(currentUser);
      } catch {
        localStorage.removeItem("nivora_token");
        setUser(null);
      } finally {
        setLoading(false);
      }
    };

    verifySession();
  }, []);

  // Update online presence every 30 seconds.
  useEffect(() => {
    if (!user) return undefined;

    const sendHeartbeat = async () => {
      try {
        await apiRequest("/api/presence/heartbeat", {
          method: "POST",
        });
      } catch (error) {
        console.error("Unable to update online presence:", error);
      }
    };

    // Send the first heartbeat immediately.
    sendHeartbeat();

    const interval = setInterval(sendHeartbeat, 30000);

    return () => clearInterval(interval);
  }, [user]);

  const logout = () => {
    localStorage.removeItem("nivora_token");
    setUser(null);
  };

  const value = {
    user,
    setUser,
    loading,
    isAuthenticated: Boolean(user),
    logout,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}