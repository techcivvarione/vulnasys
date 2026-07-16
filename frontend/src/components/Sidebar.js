import { Link, useLocation } from "react-router-dom";
import { useState } from "react";
import { colors, spacing } from "../theme/tokens";
import useAuth from "../auth/useAuth";

/* Simple inline icons (safe, no libs) */
const icons = {
  dashboard: "▣",
  projects: "📁",
  clients: "🏢",
  reports: "📊",
  settings: "⚙",
  collapse: "⫷",
  expand: "⫸",
};

function navItemStyle(active, collapsed) {
  return {
    position: "relative",
    display: "flex",
    alignItems: "center",
    gap: collapsed ? 0 : 12,
    padding: "12px 16px",
    borderRadius: 10,
    textDecoration: "none",
    fontSize: 14,
    fontWeight: active ? 600 : 500,
    color: active ? colors.gold : colors.textMuted,
    background: active
      ? "linear-gradient(90deg, rgba(212,175,55,0.18), rgba(212,175,55,0.05), transparent)"
      : "transparent",
    border: active
      ? "1px solid rgba(212,175,55,0.3)"
      : "1px solid transparent",
    justifyContent: collapsed ? "center" : "flex-start",
    transition: "all 0.2s ease",
    cursor: "pointer",
  };
}


function Icon({ children }) {
  return (
    <span
      style={{
        fontSize: 16,
        width: 20,
        display: "flex",
        justifyContent: "center",
      }}
    >
      {children}
    </span>
  );
}

export default function Sidebar() {
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(false);
  const { user } = useAuth();

  const isActive = (path) =>
    location.pathname === path ||
    location.pathname.startsWith(path + "/");

  return (
    <aside
      style={{
        width: collapsed ? 80 : 260,
        padding: spacing.lg,
        display: "flex",
        flexDirection: "column",
        background: "linear-gradient(180deg, #0c0c0c 0%, #090909 100%)",
        borderRight: `1px solid ${colors.border}`,
        boxShadow: "inset -1px 0 0 rgba(255,255,255,0.03)",
        transition: "width 0.25s ease",
      }}
    >
      {/* LOGO */}
      <div
        style={{
          marginBottom: spacing.xl,
          textAlign: collapsed ? "center" : "left",
        }}
      >
        <img
          src="/logo.png"
          alt="VULNASYS"
          style={{
            width: collapsed ? 40 : 140,
            transition: "width 0.25s ease",
          }}
        />
        {!collapsed && (
          <div style={{ fontSize: 11, color: colors.textMuted, marginTop: 6 }}>
            by CIVVARIONE
          </div>
        )}
      </div>

      {/* NAVIGATION */}
      <nav
        style={{
          flex: 1,
          display: "flex",
          flexDirection: "column",
          gap: 6,
        }}
      >
        {/* Dashboard */}
        <Link
          to="/"
          style={navItemStyle(isActive("/"), collapsed)}
          onMouseEnter={(e) => {
            if (!isActive("/")) e.currentTarget.style.background = "#121212";
          }}
          onMouseLeave={(e) => {
            if (!isActive("/")) e.currentTarget.style.background = "transparent";
          }}
        >
          {isActive("/") && (
            <span
              style={{
                position: "absolute",
                left: 0,
                top: 8,
                bottom: 8,
                width: 3,
                borderRadius: 4,
                background: colors.gold,
              }}
            />
          )}
          <Icon>{icons.dashboard}</Icon>
          {!collapsed && "Dashboard"}
        </Link>

        {/* Projects */}
        <Link
          to="/projects"
          style={navItemStyle(isActive("/projects"), collapsed)}
          onMouseEnter={(e) => {
            if (!isActive("/projects"))
              e.currentTarget.style.background = "#121212";
          }}
          onMouseLeave={(e) => {
            if (!isActive("/projects"))
              e.currentTarget.style.background = "transparent";
          }}
        >
          {isActive("/projects") && (
            <span
              style={{
                position: "absolute",
                left: 0,
                top: 8,
                bottom: 8,
                width: 3,
                borderRadius: 4,
                background: colors.gold,
              }}
            />
          )}
          <Icon>{icons.projects}</Icon>
          {!collapsed && "Projects"}
        </Link>

        {/* Clients */}
        <Link
          to="/clients"
          style={navItemStyle(isActive("/clients"), collapsed)}
          onMouseEnter={(e) => {
            if (!isActive("/clients"))
              e.currentTarget.style.background = "#121212";
          }}
          onMouseLeave={(e) => {
            if (!isActive("/clients"))
              e.currentTarget.style.background = "transparent";
          }}
        >
          {isActive("/clients") && (
            <span
              style={{
                position: "absolute",
                left: 0,
                top: 8,
                bottom: 8,
                width: 3,
                borderRadius: 4,
                background: colors.gold,
              }}
            />
          )}
          <Icon>{icons.clients}</Icon>
          {!collapsed && "Clients"}
        </Link>

        {/* Reports */}
        <Link
          to="/reports"
          style={navItemStyle(isActive("/reports"), collapsed)}
          onMouseEnter={(e) => {
            if (!isActive("/reports"))
              e.currentTarget.style.background = "#121212";
          }}
          onMouseLeave={(e) => {
            if (!isActive("/reports"))
              e.currentTarget.style.background = "transparent";
          }}
        >
          {isActive("/reports") && (
            <span
              style={{
                position: "absolute",
                left: 0,
                top: 8,
                bottom: 8,
                width: 3,
                borderRadius: 4,
                background: colors.gold,
              }}
            />
          )}
          <Icon>{icons.reports}</Icon>
          {!collapsed && "Reports"}
        </Link>

{/* Settings */}
<Link
  to="/settings"
  style={navItemStyle(isActive("/settings"), collapsed)}
  onMouseEnter={(e) => {
    if (!isActive("/settings"))
      e.currentTarget.style.background = "#121212";
  }}
  onMouseLeave={(e) => {
    if (!isActive("/settings"))
      e.currentTarget.style.background = "transparent";
  }}
>
  {isActive("/settings") && (
    <span
      style={{
        position: "absolute",
        left: 0,
        top: 8,
        bottom: 8,
        width: 3,
        borderRadius: 4,
        background: colors.gold,
      }}
    />
  )}
  <Icon>{icons.settings}</Icon>
  {!collapsed && "Settings"}
</Link>

{/* User Management (Admin only, under Settings) */}
{user?.role === "Admin" && !collapsed && (
  <Link
    to="/settings/users"
    style={{
      marginLeft: 36,
      marginTop: 4,
      padding: "8px 12px",
      fontSize: 13,
      color: colors.textMuted,
      textDecoration: "none",
      borderRadius: 8,
    }}
  >
    👥 User Management
  </Link>
)}


</nav>
      {/* COLLAPSE BUTTON */}
      <div
        onClick={() => setCollapsed(!collapsed)}
        style={{
          cursor: "pointer",
          padding: "12px",
          textAlign: "center",
          color: colors.textMuted,
          borderTop: `1px solid ${colors.border}`,
          marginTop: spacing.md,
        }}
      >
        {collapsed ? icons.expand : icons.collapse}
      </div>
    </aside>
  );
}
