import { Box, Typography } from "@mui/material";
import { Inbox } from "lucide-react";

export default function EmptyState({ title = "Nothing to show", description }) {
  return (
    <Box textAlign="center" py={6} color="text.secondary">
      <Inbox size={36} strokeWidth={1.5} />
      <Typography variant="subtitle1" mt={1} color="text.primary">
        {title}
      </Typography>
      {description && <Typography variant="body2">{description}</Typography>}
    </Box>
  );
}
