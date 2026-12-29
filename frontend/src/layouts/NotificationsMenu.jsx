import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Badge,
  Box,
  Button,
  CircularProgress,
  Divider,
  IconButton,
  ListItemButton,
  ListItemText,
  Menu,
  Stack,
  Tooltip,
  Typography,
} from "@mui/material";
import { Bell, CheckCheck } from "lucide-react";
import api from "../api/client";
import { endpoints } from "../api/endpoints";
import { formatDateTime } from "../utils/format";

export default function NotificationsMenu() {
  const [anchor, setAnchor] = useState(null);
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const unread = useQuery({
    queryKey: ["notifications", "unread-count"],
    queryFn: async () => (await api.get(`${endpoints.notifications}unread-count/`)).data.count,
    refetchInterval: 60_000,
  });

  const list = useQuery({
    queryKey: ["notifications", "preview"],
    queryFn: async () => {
      const { data } = await api.get(endpoints.notifications, { params: { page_size: 8 } });
      return data.results;
    },
    refetchInterval: 60_000,
  });

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ["notifications"] });
  };

  const markRead = useMutation({
    mutationFn: (id) => api.post(`${endpoints.notifications}${id}/mark-read/`),
    onSuccess: invalidate,
  });

  const markAll = useMutation({
    mutationFn: () => api.post(`${endpoints.notifications}mark-all-read/`),
    onSuccess: invalidate,
  });

  const openNotification = (notification) => {
    if (!notification.is_read) {
      markRead.mutate(notification.id);
    }
    setAnchor(null);
    navigate(notification.link || "/");
  };

  return (
    <>
      <Tooltip title="Notifications">
        <IconButton color="inherit" onClick={(event) => setAnchor(event.currentTarget)}>
          <Badge badgeContent={unread.data || 0} color="error" max={99}>
            <Bell size={20} />
          </Badge>
        </IconButton>
      </Tooltip>
      <Menu
        anchorEl={anchor}
        open={Boolean(anchor)}
        onClose={() => setAnchor(null)}
        PaperProps={{ sx: { width: 390, maxHeight: 520 } }}
        anchorOrigin={{ vertical: "bottom", horizontal: "right" }}
        transformOrigin={{ vertical: "top", horizontal: "right" }}
      >
        <Stack direction="row" alignItems="center" justifyContent="space-between" px={2} py={1}>
          <Typography variant="subtitle2">Notifications</Typography>
          <Button
            size="small"
            startIcon={<CheckCheck size={16} />}
            onClick={() => markAll.mutate()}
            disabled={markAll.isPending || !unread.data}
          >
            Mark all read
          </Button>
        </Stack>
        <Divider />
        {list.isLoading && (
          <Box p={3} textAlign="center">
            <CircularProgress size={22} />
          </Box>
        )}
        {!list.isLoading && (list.data || []).length === 0 && (
          <Box p={3} textAlign="center" color="text.secondary">
            <Typography variant="body2">No notifications yet.</Typography>
          </Box>
        )}
        {(list.data || []).map((notification) => (
          <ListItemButton
            key={notification.id}
            onClick={() => openNotification(notification)}
            sx={{ alignItems: "flex-start", bgcolor: notification.is_read ? "transparent" : "action.hover" }}
          >
            <ListItemText
              primary={notification.title}
              secondary={
                <>
                  <Typography component="span" variant="body2" color="text.secondary" display="block">
                    {notification.message?.split("\n")[0]}
                  </Typography>
                  <Typography component="span" variant="caption" color="text.disabled">
                    {formatDateTime(notification.created_at)} · email {notification.email_status}
                  </Typography>
                </>
              }
              primaryTypographyProps={{ variant: "body2", fontWeight: notification.is_read ? 500 : 700 }}
            />
          </ListItemButton>
        ))}
      </Menu>
    </>
  );
}
