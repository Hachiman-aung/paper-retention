import { Navigate, useLocation } from "react-router-dom";
import { Alert, Box, CircularProgress } from "@mui/material";
import { useAuth } from "./AuthContext";
import { can, hasAny } from "../../utils/permissions";

export default function ProtectedRoute({ permission, permissions, children }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="60vh">
        <CircularProgress />
      </Box>
    );
  }

  if (!user) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  const allowed = permission ? can(user, permission) : permissions ? hasAny(user, permissions) : true;
  if (!allowed) {
    return (
      <Alert severity="error" sx={{ m: 3 }}>
        You do not have permission to view this page. Ask your administrator to review your role.
      </Alert>
    );
  }

  return children;
}
