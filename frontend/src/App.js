import { BrowserRouter, Routes, Route } from "react-router-dom";
import { useState, useEffect } from "react";

import api from "./api/client";

import Login from "./pages/Login";
import SetNewPassword from "./pages/SetNewPassword";
import Dashboard from "./pages/Dashboard";
import Projects from "./pages/Projects";
import Assets from "./pages/Assets";
import AssetWorkspace from "./pages/AssetWorkspace";
import Findings from "./pages/Findings";
import Profile from "./pages/Profile";
import Settings from "./pages/Settings";
import Users from "./pages/Users";
import Clients from "./pages/Clients";
import ClientDetail from "./pages/ClientDetail";
import ProjectDetail from "./pages/ProjectDetail";

import ProtectedRoute from "./routes/ProtectedRoute";

function App() {
  const [user, setUser] = useState(null);
  const [loadingUser, setLoadingUser] = useState(true);

  // 🔐 Restore session on refresh
  useEffect(() => {
    api
      .get("/auth/me")
      .then((res) => {
        setUser(res.data);
        setLoadingUser(false);
      })
      .catch(() => {
        setUser(null);
        setLoadingUser(false);
      });
  }, []);

  if (loadingUser) {
    return <div style={{ padding: 40 }}>Loading...</div>;
  }

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login setUser={setUser} />} />

        <Route
          path="/set-password"
          element={
            <ProtectedRoute user={user} loading={loadingUser}>
              <SetNewPassword user={user} setUser={setUser} />
            </ProtectedRoute>
          }
        />

        <Route
          path="/"
          element={
            <ProtectedRoute user={user}>
              <Dashboard user={user} setUser={setUser} />
            </ProtectedRoute>
          }
        />

        <Route
          path="/projects"
          element={
            <ProtectedRoute user={user}>
              <Projects user={user} setUser={setUser} />
            </ProtectedRoute>
          }
        />

        <Route
          path="/projects/:projectId"
          element={
            <ProtectedRoute user={user}>
              <ProjectDetail user={user} setUser={setUser} />
            </ProtectedRoute>
          }
        />

        <Route
          path="/projects/:projectId/assets"
          element={
            <ProtectedRoute user={user}>
              <Assets user={user} setUser={setUser} />
            </ProtectedRoute>
          }
        />

        <Route
          path="/assets/:assetId/findings"
          element={
            <ProtectedRoute user={user}>
              <Findings user={user} setUser={setUser} />
            </ProtectedRoute>
          }
        />

        <Route
          path="/assets/:assetId"
          element={
            <ProtectedRoute user={user}>
              <AssetWorkspace user={user} setUser={setUser} />
            </ProtectedRoute>
          }
        />

        <Route
          path="/clients"
          element={
            <ProtectedRoute user={user}>
              <Clients user={user} setUser={setUser} />
            </ProtectedRoute>
          }
        />

        <Route
          path="/clients/:clientId"
          element={
            <ProtectedRoute user={user}>
              <ClientDetail user={user} setUser={setUser} />
            </ProtectedRoute>
          }
        />

        <Route
          path="/profile"
          element={
            <ProtectedRoute user={user}>
              <Profile user={user} setUser={setUser} />
            </ProtectedRoute>
          }
        />
<Route
  path="/settings"
  element={
    <ProtectedRoute user={user} loading={loadingUser}>
  <Settings user={user} />
</ProtectedRoute>
  }
/>

<Route
  path="/settings/users"
  element={
    <ProtectedRoute user={user} loading={loadingUser}>
      <Users user={user} />
    </ProtectedRoute>
  }
/>


      </Routes>
    </BrowserRouter>
  );
}

export default App;
