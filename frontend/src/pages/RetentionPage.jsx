import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Box,
  Card,
  CardContent,
  CircularProgress,
  Grid,
  MenuItem,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from "@mui/material";
import dayjs from "dayjs";
import { CalendarClock, Gavel } from "lucide-react";
import api from "../api/client";
import { endpoints } from "../api/endpoints";
import PageHeader from "../components/PageHeader";
import StatusChip from "../components/StatusChip";
import EmptyState from "../components/EmptyState";
import { formatDate } from "../utils/format";

export default function RetentionPage() {
  const navigate = useNavigate();
  const [retentionStatus, setRetentionStatus] = useState("");
  const [legalHold, setLegalHold] = useState("");
  const [department, setDepartment] = useState("");
  const [search, setSearch] = useState("");

  const departments = useQuery({
    queryKey: ["reference-data", "departments"],
    queryFn: async () => (await api.get(endpoints.departments, { params: { page_size: 200, active: 1 } })).data.results,
    staleTime: 5 * 60_000,
  });

  const retention = useQuery({
    queryKey: ["retention", { retentionStatus, legalHold, department, search }],
    queryFn: async () =>
      (
        await api.get(endpoints.retention, {
          params: {
            retention_status: retentionStatus || undefined,
            legal_hold: legalHold || undefined,
            department: department || undefined,
            search: search || undefined,
            page_size: 200,
          },
        })
      ).data,
  });

  const rows = retention.data?.results || [];
  const today = dayjs().startOf("day");
  const dueNow = rows.filter(
    (row) => row.retention_review_date && !dayjs(row.retention_review_date).isAfter(today) && !row.legal_hold
  ).length;
  const held = rows.filter((row) => row.legal_hold).length;
  const upcoming = rows.filter((row) => {
    if (!row.retention_review_date || row.legal_hold) {
      return false;
    }
    const review = dayjs(row.retention_review_date);
    return review.isAfter(today) && review.isBefore(today.add(90, "day"));
  }).length;

  return (
    <>
      <PageHeader
        title="Retention register"
        subtitle="Approved records ordered by retention review date. Suggestions are guidance and are never applied automatically."
      />

      <Grid container spacing={2} mb={2.5}>
        <Grid item xs={12} sm={4}>
          <Card>
            <CardContent>
              <Stack direction="row" alignItems="center" spacing={1}>
                <CalendarClock size={18} />
                <Typography variant="body2" color="text.secondary">
                  Review due now
                </Typography>
              </Stack>
              <Typography variant="h4">{dueNow}</Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={4}>
          <Card>
            <CardContent>
              <Stack direction="row" alignItems="center" spacing={1}>
                <CalendarClock size={18} />
                <Typography variant="body2" color="text.secondary">
                  Due in next 90 days
                </Typography>
              </Stack>
              <Typography variant="h4">{upcoming}</Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={4}>
          <Card>
            <CardContent>
              <Stack direction="row" alignItems="center" spacing={1}>
                <Gavel size={18} />
                <Typography variant="body2" color="text.secondary">
                  On legal hold
                </Typography>
              </Stack>
              <Typography variant="h4">{held}</Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      <Card>
        <CardContent>
          <Grid container spacing={2} mb={2}>
            <Grid item xs={12} md={4}>
              <TextField
                fullWidth
                size="small"
                label="Search"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />
            </Grid>
            <Grid item xs={6} md={2.5}>
              <TextField
                select
                fullWidth
                size="small"
                label="Retention status"
                value={retentionStatus}
                onChange={(event) => setRetentionStatus(event.target.value)}
              >
                <MenuItem value="">All</MenuItem>
                <MenuItem value="active">Active</MenuItem>
                <MenuItem value="extended">Extended</MenuItem>
                <MenuItem value="eligible_for_review">Eligible for review</MenuItem>
              </TextField>
            </Grid>
            <Grid item xs={6} md={2.5}>
              <TextField
                select
                fullWidth
                size="small"
                label="Legal hold"
                value={legalHold}
                onChange={(event) => setLegalHold(event.target.value)}
              >
                <MenuItem value="">All</MenuItem>
                <MenuItem value="1">On hold</MenuItem>
                <MenuItem value="0">Not held</MenuItem>
              </TextField>
            </Grid>
            <Grid item xs={12} md={3}>
              <TextField
                select
                fullWidth
                size="small"
                label="Department"
                value={department}
                onChange={(event) => setDepartment(event.target.value)}
              >
                <MenuItem value="">All</MenuItem>
                {(departments.data || []).map((item) => (
                  <MenuItem key={item.id} value={item.id}>
                    {item.name}
                  </MenuItem>
                ))}
              </TextField>
            </Grid>
          </Grid>

          {retention.isLoading ? (
            <Box display="flex" justifyContent="center" py={6}>
              <CircularProgress />
            </Box>
          ) : rows.length === 0 ? (
            <EmptyState title="No records in the retention queue" description="Approved records will appear here once retention is confirmed." />
          ) : (
            <Table size="small" sx={{ minWidth: 900 }}>
              <TableHead>
                <TableRow>
                  <TableCell>Reference</TableCell>
                  <TableCell>Title</TableCell>
                  <TableCell>Department</TableCell>
                  <TableCell>Retention</TableCell>
                  <TableCell>Review date</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell>Legal hold</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {rows.map((row) => {
                  const overdue = row.retention_review_date && !dayjs(row.retention_review_date).isAfter(today);
                  return (
                    <TableRow
                      key={row.id}
                      hover
                      sx={{ cursor: "pointer" }}
                      onClick={() => navigate(`/documents/${row.id}`)}
                    >
                      <TableCell sx={{ fontWeight: 600 }}>{row.reference_number}</TableCell>
                      <TableCell>{row.title}</TableCell>
                      <TableCell>{row.department?.name}</TableCell>
                      <TableCell>{row.retention_status_label || "Not set"}</TableCell>
                      <TableCell sx={{ color: overdue && !row.legal_hold ? "error.main" : "inherit", fontWeight: overdue ? 700 : 500 }}>
                        {formatDate(row.retention_review_date)}
                      </TableCell>
                      <TableCell>
                        <StatusChip value={row.status} label={row.status_label} />
                      </TableCell>
                      <TableCell>
                        {row.legal_hold ? <StatusChip value="critical" label="On hold" /> : "-"}
                      </TableCell>
                    </TableRow>
                  );
                })}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </>
  );
}
