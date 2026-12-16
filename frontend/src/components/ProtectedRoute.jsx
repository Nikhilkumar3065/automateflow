import { Navigate } from "react-router-dom";

export default function ProtectedRoute({
  auth,
  children,
}) {
  if (auth.loading) {
    return (
      <div className="page-loader">
        Loading AutomateFlow...
      </div>
    );
  }

  if (!auth.isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return children;
}