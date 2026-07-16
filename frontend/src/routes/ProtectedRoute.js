import { Navigate, useLocation } from "react-router-dom";

export default function ProtectedRoute({ user, loading, children }) {
  const location = useLocation();

  // wait until auth check finishes
  if (loading) {
    return null; // or a spinner if you want
  }

  // not logged in
  if (!user) {
    return <Navigate to="/login" replace />;
  }

  // Fix: accounts created via bootstrap or admin invite start with
  // must_set_password=true (audit Section 6.1 -- no more hardcoded
  // passwords, every account is forced to set its own on first login).
  // Previously there was no UI path to reach /auth/set-password at all,
  // so a fresh account would log in successfully and then be stuck with
  // no way to proceed. Redirect to the new set-password screen instead.
  if (user.must_set_password && location.pathname !== "/set-password") {
    return <Navigate to="/set-password" replace />;
  }

  // logged in
  return children;
}
