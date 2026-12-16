import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { CircleUserRound, LogOut } from "lucide-react";

export default function Navbar({ auth }) {
  const navigate = useNavigate();

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleLogout = async () => {
    setLoading(true);
    setError("");

    try {
      await auth.logout();

      navigate("/login", { replace: true });
    } catch (err) {
      setError(err.message || "Logout failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <header className="navbar">

      <div className="navbar-title">
        Automation Workspace
      </div>

      <div className="navbar-user">

        {error && (
          <span className="logout-error" role="alert">
            {error}
          </span>
        )}

        <CircleUserRound size={23} />

        <span>{auth.user?.username}</span>

        <button
          className="logout-button"
          onClick={handleLogout}
          disabled={loading}
        >
          <LogOut size={17} />

          {loading ? "Logging out..." : "Logout"}
        </button>

      </div>

    </header>
  );
}