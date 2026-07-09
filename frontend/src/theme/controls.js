import { colors, radius } from "./tokens";

export const inputStyle = {
  backgroundColor: colors.bgSoft,
  border: `1px solid ${colors.border}`,
  color: colors.text,
  padding: "10px 12px",
  borderRadius: radius.sm,
  outline: "none",
};

export const textareaStyle = {
  ...inputStyle,
  resize: "vertical",
  minHeight: 80,
};

export const selectStyle = {
  ...inputStyle,
  cursor: "pointer",
};

export const buttonPrimary = {
  background: colors.gold,
  border: "none",
  color: "#000",
  padding: "10px 14px",
  borderRadius: radius.sm,
  fontWeight: 600,
  cursor: "pointer",
};

export const buttonGhost = {
  background: "transparent",
  border: `1px solid ${colors.border}`,
  color: colors.text,
  padding: "10px 14px",
  borderRadius: radius.sm,
  cursor: "pointer",
};
