import { Chip } from "@mui/material";

const colors = {
  draft: "default",
  pending_approval: "warning",
  returned: "info",
  approved: "success",
  rejected: "error",
  disposal_requested: "warning",
  disposal_approved: "info",
  closed: "default",
  active: "success",
  extended: "info",
  eligible_for_review: "warning",
  pending: "warning",
  sent: "success",
  failed: "error",
  skipped: "default",
  clean: "success",
  infected: "error",
  critical: "error",
  high: "warning",
  medium: "info",
  low: "default",
};

export default function StatusChip({ value, label, size = "small" }) {
  if (!value) {
    return null;
  }
  const text = label || String(value).replaceAll("_", " ");
  return (
    <Chip
      size={size}
      label={text}
      color={colors[value] || "default"}
      variant={colors[value] === "default" ? "outlined" : "filled"}
      sx={{ textTransform: "capitalize", fontWeight: 600 }}
    />
  );
}
