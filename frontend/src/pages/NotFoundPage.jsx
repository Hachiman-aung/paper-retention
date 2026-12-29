import { Box, Button, Typography } from "@mui/material";
import { useNavigate } from "react-router-dom";

export default function NotFoundPage() {
  const navigate = useNavigate();
  return (
    <Box textAlign="center" py={10}>
      <Typography variant="h3" color="text.secondary">
        404
      </Typography>
      <Typography variant="h6" mt={1}>
        Page not found
      </Typography>
      <Typography variant="body2" color="text.secondary" mt={1} mb={3}>
        The page may have moved, or you may not have access to it.
      </Typography>
      <Button variant="contained" onClick={() => navigate("/")}>
        Back to dashboard
      </Button>
    </Box>
  );
}
