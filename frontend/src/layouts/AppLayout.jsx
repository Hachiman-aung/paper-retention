import { useState } from "react";
import { Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  AppBar,
  Avatar,
  Box,
  Divider,
  Drawer,
  IconButton,
  List,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Menu,
  MenuItem,
  Stack,
  Switch,
  Toolbar,
  Typography,
  useMediaQuery,
  useTheme,
} from "@mui/material";
import {
  CheckSquare,
  FileText,
  LayoutDashboard,
  LogOut,
  Menu as MenuIcon,
  ScrollText,
  Settings,
  ShieldCheck,
  Trash2,
  Timer,
} from "lucide-react";
import { useAuth } from "../features/auth/AuthContext";
import { can, hasAny } from "../utils/permissions";
import NotificationsMenu from "./NotificationsMenu";
import api from "../api/client";
import { endpoints } from "../api/endpoints";
import { useToast } from "../app/ToastProvider";

const drawerWidth = 250;

const navigation = [
  { label: "Dashboard", path: "/", icon: LayoutDashboard },
  { label: "Documents", path: "/documents", icon: FileText, permission: "document.view" },
  { label: "Approvals", path: "/approvals", icon: CheckSquare, permission: "document.approve" },
  { label: "Retention", path: "/retention", icon: Timer, permission: "retention.configure" },
  {
    label: "Disposal",
    path: "/disposal",
    icon: Trash2,
    permissions: ["disposal.request", "disposal.approve", "destruction.record"],
  },
  { label: "Audit", path: "/audit", icon: ScrollText, permission: "audit.view" },
  { label: "Administration", path: "/admin", icon: Settings, permission: "system.configure" },
];

export default function AppLayout() {
  const { user, logout, refreshUser } = useAuth();
  const { notify } = useToast();
  const theme = useTheme();
  const desktop = useMediaQuery(theme.breakpoints.up("md"));
  const [mobileOpen, setMobileOpen] = useState(false);
  const [userMenu, setUserMenu] = useState(null);
  const [preferencesBusy, setPreferencesBusy] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();

  const visibleNav = navigation.filter((item) =>
    item.permission ? can(user, item.permission) : item.permissions ? hasAny(user, item.permissions) : true
  );

  const handleLogout = async () => {
    setUserMenu(null);
    await logout();
    navigate("/login", { replace: true });
  };

  const toggleReminders = async (event) => {
    setPreferencesBusy(true);
    try {
      await api.patch(endpoints.preferences, {
        mute_noncritical_reminders: event.target.checked,
      });
      await refreshUser();
      notify("Reminder preference updated.");
    } catch {
      notify("Could not update your preference.", "error");
    } finally {
      setPreferencesBusy(false);
    }
  };

  const drawerContent = (
    <Box sx={{ display: "flex", flexDirection: "column", height: "100%" }}>
      <Toolbar sx={{ gap: 1.5 }}>
        <Box
          sx={{
            width: 34,
            height: 34,
            borderRadius: "50%",
            bgcolor: "primary.main",
            color: "white",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          <ShieldCheck size={20} />
        </Box>
        <Box>
          <Typography variant="subtitle1" lineHeight={1.1}>
            DocuFlow
          </Typography>
          <Typography variant="caption" color="text.secondary">
            Records Management
          </Typography>
        </Box>
      </Toolbar>
      <Divider />
      <List sx={{ px: 1, py: 2, flexGrow: 1 }}>
        {visibleNav.map((item) => {
          const Icon = item.icon;
          const selected =
            item.path === "/" ? location.pathname === "/" : location.pathname.startsWith(item.path);
          return (
            <ListItemButton
              key={item.path}
              selected={selected}
              onClick={() => {
                navigate(item.path);
                setMobileOpen(false);
              }}
              sx={{ borderRadius: 2, mb: 0.5 }}
            >
              <ListItemIcon sx={{ minWidth: 38 }}>
                <Icon size={20} />
              </ListItemIcon>
              <ListItemText primary={item.label} primaryTypographyProps={{ fontWeight: selected ? 700 : 500 }} />
            </ListItemButton>
          );
        })}
      </List>
      <Divider />
      <Box p={2}>
        <Typography variant="caption" color="text.secondary">
          {user?.department?.name || "No department assigned"}
        </Typography>
        <Typography variant="body2" fontWeight={600}>
          {user?.role?.name || "No role assigned"}
        </Typography>
      </Box>
    </Box>
  );

  return (
    <Box display="flex" minHeight="100vh">
      <AppBar
        position="fixed"
        color="inherit"
        elevation={0}
        sx={{
          width: { md: `calc(100% - ${drawerWidth}px)` },
          ml: { md: `${drawerWidth}px` },
          borderBottom: "1px solid #e4e7ec",
          bgcolor: "background.paper",
        }}
      >
        <Toolbar>
          {!desktop && (
            <IconButton edge="start" onClick={() => setMobileOpen(true)} sx={{ mr: 1 }}>
              <MenuIcon size={22} />
            </IconButton>
          )}
          <Typography variant="subtitle1" sx={{ flexGrow: 1 }}>
            {visibleNav.find((item) =>
              item.path === "/" ? location.pathname === "/" : location.pathname.startsWith(item.path)
            )?.label || "DocuFlow"}
          </Typography>
          <NotificationsMenu />
          <IconButton onClick={(event) => setUserMenu(event.currentTarget)} sx={{ ml: 1 }}>
            <Avatar sx={{ width: 32, height: 32, bgcolor: "secondary.main", fontSize: 14 }}>
              {(user?.display_name || user?.username || "?").slice(0, 1).toUpperCase()}
            </Avatar>
          </IconButton>
          <Menu anchorEl={userMenu} open={Boolean(userMenu)} onClose={() => setUserMenu(null)}>
            <Box px={2} py={1}>
              <Typography variant="subtitle2">{user?.display_name}</Typography>
              <Typography variant="caption" color="text.secondary">
                {user?.role?.name} · {user?.department?.name || "Central"}
              </Typography>
            </Box>
            <Divider />
            <MenuItem disableRipple sx={{ gap: 1 }}>
              <Typography variant="body2" sx={{ flexGrow: 1 }}>
                Mute reminder emails
              </Typography>
              <Switch
                size="small"
                checked={Boolean(user?.mute_noncritical_reminders)}
                onChange={toggleReminders}
                disabled={preferencesBusy}
              />
            </MenuItem>
            <Divider />
            <MenuItem onClick={handleLogout}>
              <ListItemIcon>
                <LogOut size={18} />
              </ListItemIcon>
              Sign out
            </MenuItem>
          </Menu>
        </Toolbar>
      </AppBar>

      <Box component="nav" sx={{ width: { md: drawerWidth }, flexShrink: { md: 0 } }}>
        <Drawer
          variant={desktop ? "permanent" : "temporary"}
          open={desktop ? true : mobileOpen}
          onClose={() => setMobileOpen(false)}
          ModalProps={{ keepMounted: true }}
          sx={{
            "& .MuiDrawer-paper": {
              width: drawerWidth,
              boxSizing: "border-box",
              borderRight: "1px solid #e4e7ec",
            },
          }}
        >
          {drawerContent}
        </Drawer>
      </Box>

      <Box
        component="main"
        sx={{
          flexGrow: 1,
          width: { md: `calc(100% - ${drawerWidth}px)` },
          minWidth: 0,
        }}
      >
        <Toolbar />
        <Box p={{ xs: 2, md: 3.5 }}>
          <Outlet />
        </Box>
      </Box>
    </Box>
  );
}
