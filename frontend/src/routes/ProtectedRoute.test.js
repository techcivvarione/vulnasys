import { render, screen } from "@testing-library/react";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import ProtectedRoute from "./ProtectedRoute";

function renderAt(path, user, loading = false) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route
          path="/"
          element={
            <ProtectedRoute user={user} loading={loading}>
              <div>Protected Content</div>
            </ProtectedRoute>
          }
        />
        <Route
          path="/set-password"
          element={
            <ProtectedRoute user={user} loading={loading}>
              <div>Set Password Page</div>
            </ProtectedRoute>
          }
        />
        <Route path="/login" element={<div>Login Page</div>} />
      </Routes>
    </MemoryRouter>
  );
}

describe("ProtectedRoute", () => {
  it("redirects to /login when not authenticated", () => {
    renderAt("/", null);
    expect(screen.getByText("Login Page")).toBeInTheDocument();
  });

  it("renders children when authenticated and password already set", () => {
    renderAt("/", { id: 1, role: "Admin", must_set_password: false });
    expect(screen.getByText("Protected Content")).toBeInTheDocument();
  });

  // Regression test: fresh/rotated accounts (must_set_password=true)
  // previously had no reachable UI path to /auth/set-password at all --
  // login would succeed and then the user would be stuck. ProtectedRoute
  // now redirects them there instead of into the normal app.
  it("redirects to /set-password when must_set_password is true", () => {
    renderAt("/", { id: 1, role: "Admin", must_set_password: true });
    expect(screen.getByText("Set Password Page")).toBeInTheDocument();
  });

  it("does not redirect-loop when already on /set-password", () => {
    renderAt("/set-password", { id: 1, role: "Admin", must_set_password: true });
    expect(screen.getByText("Set Password Page")).toBeInTheDocument();
  });

  it("renders nothing while auth state is still loading", () => {
    const { container } = renderAt("/", null, true);
    expect(container).toBeEmptyDOMElement();
  });
});
