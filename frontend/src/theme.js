import { createTheme } from "@mui/material/styles";

const theme = createTheme({
  palette: {
    mode: "light",
    primary: { main: "#1f4e79", light: "#3f72a5", dark: "#123653" },
    secondary: { main: "#0f766e" },
    background: { default: "#f5f7fa", paper: "#ffffff" },
    error: { main: "#b42318" },
    success: { main: "#067647" },
    warning: { main: "#b54708" },
  },
  typography: {
    fontFamily: "'Segoe UI', system-ui, -apple-system, Roboto, sans-serif",
    h4: { fontWeight: 700 },
    h5: { fontWeight: 700 },
    h6: { fontWeight: 700 },
    subtitle1: { fontWeight: 600 },
    button: { textTransform: "none", fontWeight: 600 },
  },
  shape: { borderRadius: 10 },
  components: {
    MuiCard: { defaultProps: { elevation: 0 }, styleOverrides: { root: { border: "1px solid #e4e7ec" } } },
    MuiPaper: { styleOverrides: { root: { backgroundImage: "none" } } },
    MuiButton: { defaultProps: { disableElevation: true } },
    MuiTableHead: { styleOverrides: { root: { backgroundColor: "#f9fafb" } } },
    MuiTableCell: { styleOverrides: { head: { fontWeight: 700, color: "#475467" } } },
  },
});

export default theme;
