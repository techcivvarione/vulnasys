import { colors, radius, spacing } from "../theme/tokens";
import { typography as typo } from "../theme/typography";

export default function Panel({ title, children }) {
  const titleStyle = typo?.h3 || {
    fontSize: 13,
    fontWeight: 600,
    letterSpacing: 0.6,
    textTransform: "uppercase",
  };

  return (
    <div
      className="panel"
      style={{
        position: "relative",
        background:
          "linear-gradient(180deg, rgba(255,255,255,0.03), rgba(0,0,0,0.35))",
        border: `1px solid ${colors.border}`,
        borderRadius: radius.lg,
        padding: spacing.lg,
        boxShadow:
          "0 12px 28px rgba(0,0,0,0.75), inset 0 1px 0 rgba(255,255,255,0.05)",
        transition: "border-color 0.2s ease, box-shadow 0.2s ease",
      }}
    >
      {/* gold glow overlay */}
      <div
        className="panel-glow"
        style={{
          position: "absolute",
          inset: 0,
          borderRadius: radius.lg,
          pointerEvents: "none",
          boxShadow: "inset 0 0 0 1px rgba(212,175,55,0)",
          transition: "box-shadow 0.2s ease",
        }}
      />

      {title && (
        <div
          style={{
            marginBottom: spacing.md,
            paddingBottom: spacing.sm,
            borderBottom: `1px solid ${colors.border}`,
            color: colors.gold,
            ...titleStyle,
          }}
        >
          {title}
        </div>
      )}

      {children}

      <style>{`
        /* Hover = emphasis, NOT movement */
        .panel:hover {
          border-color: ${colors.gold};
          box-shadow:
            0 14px 32px rgba(0,0,0,0.85),
            inset 0 1px 0 rgba(255,255,255,0.06);
        }

        .panel:hover .panel-glow {
          box-shadow: inset 0 0 0 1px rgba(212,175,55,0.35);
        }

        /* Focus inside panel (inputs, selects) */
        .panel:focus-within {
          border-color: ${colors.gold};
        }
      `}</style>
    </div>
  );
}
