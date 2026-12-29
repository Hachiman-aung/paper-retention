import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import {
  Box,
  Card,
  CardContent,
  CircularProgress,
  Grid,
  LinearProgress,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Typography,
} from "@mui/material";
import { BarChart3, CheckSquare, Clock, FileText, ShieldAlert } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import api from "../api/client";
import { endpoints } from "../api/endpoints";
import PageHeader from "../components/PageHeader";
import StatusChip from "../components/StatusChip";
import { formatDate, titleCase } from "../utils/format";
import { useAuth } from "../features/auth/AuthContext";

function StatCard({ icon: Icon, label, value, color = "primary.main" }) {
  return (
    <Card>
      <CardContent>
        <Stack direction="row" alignItems="center" justifyContent="space-between">
          <Box>
            <Typography variant="body2" color="text.secondary">
              {label}
            </Typography>
            <Typography variant="h4" mt={0.5}>
              {value}
            </Typography>
          </Box>
          <Box
            sx={{
              width: 44,
              height: 44,
              borderRadius: 2,
              color,
              bgcolor: "action.hover",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
            }}
          >
            <Icon size={22} />
          </Box>
        </Stack>
      </CardContent>
    </Card>
  );
}

export default function DashboardPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { data, isLoading, error } = useQuery({
    queryKey: ["dashboard"],
    queryFn: async () => (await api.get(endpoints.dashboard)).data,
  });

  if (isLoading) {
    return (
      <Box display="flex" justifyContent="center" py={8}>
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return <Typography color="error">Could not load the dashboard.</Typography>;
  }

  const statusEntries = Object.entries(data.by_status || {});

  return (
    <>
      <PageHeader
        title={`Welcome, ${user?.display_name || "records team"}`}
        subtitle="A live view of records under your responsibility."
      />
      <Grid container spacing={2.5}>
        <Grid item xs={12} sm={6} lg={3}>
          <StatCard icon={FileText} label="Documents in view" value={data.total_documents} />
        </Grid>
        <Grid item xs={12} sm={6} lg={3}>
          <StatCard icon={CheckSquare} label="Pending my approvals" value={data.pending_approvals} color="warning.main" />
        </Grid>
        <Grid item xs={12} sm={6} lg={3}>
          <StatCard icon={Clock} label="Retention due" value={data.retention_due} color="info.main" />
        </Grid>
        <Grid item xs={12} sm={6} lg={3}>
          <StatCard icon={ShieldAlert} label="Legal holds" value={data.legal_holds} color="error.main" />
        </Grid>

        <Grid item xs={12} lg={8}>
          <Card sx={{ height: "100%" }}>
            <CardContent>
              <Stack direction="row" alignItems="center" spacing={1} mb={2}>
                <BarChart3 size={18} />
                <Typography variant="subtitle1">Registrations in the last 6 months</Typography>
              </Stack>
              {(data.monthly || []).length === 0 ? (
                <Typography variant="body2" color="text.secondary">
                  No documents registered yet.
                </Typography>
              ) : (
                <Box height={280}>
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data.monthly}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="month" />
                      <YAxis allowDecimals={false} />
                      <Tooltip />
                      <Bar dataKey="count" name="Documents" fill="#1f4e79" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </Box>
              )}
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} lg={4}>
          <Card sx={{ height: "100%" }}>
            <CardContent>
              <Typography variant="subtitle1" mb={2}>
                Status overview
              </Typography>
              <Stack spacing={1.5}>
                {statusEntries.length === 0 && (
                  <Typography variant="body2" color="text.secondary">
                    No documents yet.
                  </Typography>
                )}
                {statusEntries.map(([status, count]) => (
                  <Box key={status}>
                    <Stack direction="row" justifyContent="space-between" mb={0.5}>
                      <StatusChip value={status} label={titleCase(status)} />
                      <Typography variant="body2" fontWeight={600}>
                        {count}
                      </Typography>
                    </Stack>
                    <LinearProgress
                      variant="determinate"
                      value={data.total_documents ? (count / data.total_documents) * 100 : 0}
                      sx={{ height: 6, borderRadius: 3 }}
                    />
                  </Box>
                ))}
              </Stack>
              <Typography variant="subtitle1" mt={3} mb={1}>
                Departments
              </Typography>
              {(data.by_department || []).slice(0, 6).map((row) => (
                <Stack key={row.department} direction="row" justifyContent="space-between" py={0.4}>
                  <Typography variant="body2">{row.department}</Typography>
                  <Typography variant="body2" fontWeight={600}>
                    {row.count}
                  </Typography>
                </Stack>
              ))}
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12}>
          <Card>
            <CardContent>
              <Typography variant="subtitle1" mb={2}>
                Recently registered
              </Typography>
              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Reference</TableCell>
                    <TableCell>Title</TableCell>
                    <TableCell>Department</TableCell>
                    <TableCell>Status</TableCell>
                    <TableCell>Registered</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {(data.recent_documents || []).map((document) => (
                    <TableRow
                      key={document.id}
                      hover
                      sx={{ cursor: "pointer" }}
                      onClick={() => navigate(`/documents/${document.id}`)}
                    >
                      <TableCell>{document.reference_number}</TableCell>
                      <TableCell>{document.title}</TableCell>
                      <TableCell>{document.department?.name}</TableCell>
                      <TableCell>
                        <StatusChip value={document.status} label={document.status_label} />
                      </TableCell>
                      <TableCell>{formatDate(document.created_at)}</TableCell>
                    </TableRow>
                  ))}
                  {(data.recent_documents || []).length === 0 && (
                    <TableRow>
                      <TableCell colSpan={5} align="center">
                        No documents yet.
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </>
  );
}
