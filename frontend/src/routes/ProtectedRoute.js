import { Navigate } from "react-router-dom";

export default function ProtectedRoute({ user, loading, children }) {
  // ⏳ wait until auth check finishes
  if (loading) {
    return null; // or a spinner if you want
  }

  // ❌ not logged in
  if (!user) {
    return <Navigate to="/login" replace />;
  }

  // ✅ logged in
  return children;
}
