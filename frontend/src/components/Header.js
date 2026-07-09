import { useState, useRef, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import api from "../api/client";
import { colors, spacing } from "../theme/tokens";

export default function Header({ user, setUser }) {
  const [open, setOpen] = useState(false);
  const menuRef = useRef(null);
  const navigate = useNavigate();

  // Close dropdown on outside click
  useEffect(() => {
    const handler = (e) => {
      if (menuRef.current && !menuRef.current.contains(e.target)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, []);

  const logout = async () => {
    try {
      await api.post("/auth/logout");
    } catch (err) {
      console.warn("Logout request failed, clearing session anyway");
    } finally {
      setUser(null);
      navigate("/login");
    }
  };

  return (
    <header
      style={{
        height: 56,
        padding: `0 ${spacing.lg}px`,
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        borderBottom: `1px solid ${colors.border}`,
        backgroundColor: "#0f1116",
      }}
    >
      {/* SEARCH */}
      <input
        placeholder="Search…"
        style={{
          backgroundColor: "#12141a",
          border: `1px solid ${colors.border}`,
          borderRadius: 8,
          padding: "6px 12px",
          color: colors.text,
          width: 260,
          outline: "none",
        }}
      />

      {/* RIGHT SIDE */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 18,
          position: "relative",
        }}
        ref={menuRef}
      >
        {/* Notifications */}
        <span
          style={{
            color: colors.textMuted,
            cursor: "pointer",
            fontSize: 16,
          }}
        >
          🔔
        </span>

        {/* User menu */}
        <div
          onClick={() => setOpen(!open)}
          style={{
            display: "flex",
            alignItems: "center",
            gap: 6,
            cursor: "pointer",
            color: colors.textMuted,
            fontSize: 13,
          }}
        >
          <span
            style={{
              width: 28,
              height: 28,
              borderRadius: "50%",
              background: "#1a1d25",
              border: `1px solid ${colors.border}`,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              fontWeight: 600,
              color: colors.gold,
            }}
          >
            {user?.username?.[0]?.toUpperCase() || "U"}
          </span>
          <span>{user?.username || "User"} ▾</span>
        </div>

        {/* Dropdown */}
        {open && (
          <div
            style={{
              position: "absolute",
              right: 0,
              top: 42,
              width: 180,
              background: "#0f1116",
              border: `1px solid ${colors.border}`,
              borderRadius: 10,
              boxShadow: "0 12px 40px rgba(0,0,0,0.6)",
              overflow: "hidden",
              zIndex: 50,
            }}
          >
            <div
              style={{
                padding: 12,
                borderBottom: `1px solid ${colors.border}`,
                fontSize: 12,
              }}
            >
              <div style={{ color: colors.text }}>{user?.username}</div>
              <div style={{ color: colors.textMuted, marginTop: 2 }}>
                {user?.role?.name}
              </div>
            </div>

            {/* Profile */}
            <div
              onClick={() => {
                setOpen(false);
                navigate("/profile");
              }}
              style={{
                padding: 12,
                fontSize: 13,
                cursor: "pointer",
                color: colors.text,
              }}
              onMouseEnter={(e) =>
                (e.currentTarget.style.background = "#141722")
              }
              onMouseLeave={(e) =>
                (e.currentTarget.style.background = "transparent")
              }
            >
              Profile
            </div>

            {/* Logout */}
            <div
              onClick={logout}
              style={{
                padding: 12,
                fontSize: 13,
                cursor: "pointer",
                color: "#ff6b6b",
              }}
              onMouseEnter={(e) =>
                (e.currentTarget.style.background = "#141722")
              }
              onMouseLeave={(e) =>
                (e.currentTarget.style.background = "transparent")
              }
            >
              Logout
            </div>
          </div>
        )}
      </div>
    </header>
  );
}
