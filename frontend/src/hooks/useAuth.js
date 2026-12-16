import { useState, useEffect } from "react";
import authService from "../services/authService";

export default function useAuth() {
  const [user, setUser] = useState(null);

  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    const initializeAuth = async () => {
      const token = authService.getToken();

      if (!token) {
        if (active) setLoading(false);
        return;
      }

      try {
        const currentUser =
          await authService.getCurrentUser();

        if (active) setUser(currentUser);
      } catch (error) {
        if (active) {
          if ([401, 403].includes(error.response?.status)) {
            authService.removeToken();
          }

          setUser(null);
        }
      } finally {
        if (active) setLoading(false);
      }
    };

    initializeAuth();

    return () => {
      active = false;
    };
  }, []);

  const login = async (data) => {
    const response = await authService.login(data);

    authService.saveToken(response.token);
    setUser(response.user);

    return response;
  };

  const register = async (data) => {
    const response = await authService.register(data);

    authService.saveToken(response.token);
    setUser(response.user);

    return response;
  };

  const logout = async () => {
    try {
      await authService.logout();
    } catch (error) {
      if (![401, 403].includes(error.response?.status)) {
        throw new Error(
          "Logout failed. Check your connection and try again."
        );
      }
    }

    authService.removeToken();
    setUser(null);
  };

  return {
    user,
    loading,
    login,
    register,
    logout,
    isAuthenticated: Boolean(user),
  };
}