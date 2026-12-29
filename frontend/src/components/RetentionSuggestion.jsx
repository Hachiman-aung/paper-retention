import { Alert, AlertTitle } from "@mui/material";

export default function RetentionSuggestion({ display, title = "Suggested retention" }) {
  return (
    <Alert severity="info" variant="outlined">
      <AlertTitle>{title}</AlertTitle>
      {display
        ? `${display}. This is a reference suggestion only. Confirm the applicable business, legal, contractual, or regulatory requirement before final approval.`
        : "No suggestion is configured for this record type. Confirm the applicable business, legal, contractual, or regulatory requirement before final approval."}
    </Alert>
  );
}
