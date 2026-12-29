import { useDeferredValue, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Box,
  Button,
  Card,
  CardContent,
  CircularProgress,
  Grid,
  Table,
  TableBody,
  TableCell,
  TablePagination,
  TableRow,
  TableHead,
  TextField,
  Tooltip,
  Typography,
} from "@mui/material";
import { Download, Search } from "lucide-react";
import dayjs from "dayjs";
import api from "../api/client";
import { endpoints } from "../api/endpoints";
import PageHeader from "../components/PageHeader";
import { formatDateTime } from "../utils/format";
import { useToast } from "../app/ToastProvider";

export default function AuditPage() {
  const { notify } = useToast();
  const [search, setSearch] = useState("");
  const deferredSearch = useDeferredValue(search);
  const [action, setAction] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [page, setPage] = useState(0);
  const [pageSize, setPageSize] = useState(50);
  const [exporting, setExporting] = useState(false);

  const params = {
    page: page + 1,
    page_size: pageSize,
    search: deferredSearch || undefined,
    action: action || undefined,
    date_from: from ? dayjs(from).startOf("day").toISOString() : undefined,
    date_to: to ? dayjs(to).endOf("day").toISOString() : undefined,
  };

  const logs = useQuery({
    queryKey: ["audit", params],
    queryFn: async () => (await api.get(endpoints.audit, { params })).data,
  });

  const exportCsv = async () => {
    setExporting(true);
    try {
      const response = await api.get(`${endpoints.audit}export/`, {
        params: {
          search: deferredSearch || undefined,
          action: action || undefined,
          date_from: params.date_from,
          date_to: params.date_to,
        },
        responseType: "blob",
      });
      const url = URL.createObjectURL(response.data);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = "audit-log.csv";
      anchor.click();
      URL.revokeObjectURL(url);
      notify("Audit log exported.");
    } catch {
      notify("Export failed.", "error");
    } finally {
      setExporting(false);
    }
  };

  return (
    <>
      <PageHeader
        title="Audit log"
        subtitle="Append-only record of system activity. Entries cannot be edited or deleted."
        actions={
          <Button variant="outlined" startIcon={<Download size={16} />} onClick={exportCsv} disabled={exporting}>
            Export CSV
          </Button>
        }
      />
      <Card>
        <CardContent>
          <Grid container spacing={2} mb={2}>
            <Grid item xs={12} md={4}>
              <TextField
                fullWidth
                size="small"
                label="Search"
                value={search}
                onChange={(event) => {
                  setSearch(event.target.value);
                  setPage(0);
                }}
                InputProps={{ startAdornment: <Search size={16} style={{ marginRight: 8 }} /> }}
              />
            </Grid>
            <Grid item xs={12} md={3}>
              <TextField
                fullWidth
                size="small"
                label="Action"
                placeholder="e.g. document.approved"
                value={action}
                onChange={(event) => {
                  setAction(event.target.value);
                  setPage(0);
                }}
              />
            </Grid>
            <Grid item xs={6} md={2.5}>
              <TextField
                fullWidth
                size="small"
                type="date"
                label="From"
                InputLabelProps={{ shrink: true }}
                value={from}
                onChange={(event) => {
                  setFrom(event.target.value);
                  setPage(0);
                }}
              />
            </Grid>
            <Grid item xs={6} md={2.5}>
              <TextField
                fullWidth
                size="small"
                type="date"
                label="To"
                InputLabelProps={{ shrink: true }}
                value={to}
                onChange={(event) => {
                  setTo(event.target.value);
                  setPage(0);
                }}
              />
            </Grid>
          </Grid>

          {logs.isLoading ? (
            <Box display="flex" justifyContent="center" py={6}>
              <CircularProgress />
            </Box>
          ) : (
            <>
              <Table size="small" sx={{ minWidth: 1000 }}>
                <TableHead>
                  <TableRow>
                    <TableCell>Timestamp</TableCell>
                    <TableCell>Actor</TableCell>
                    <TableCell>Action</TableCell>
                    <TableCell>Entity</TableCell>
                    <TableCell>Document</TableCell>
                    <TableCell>IP address</TableCell>
                    <TableCell>Details</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {(logs.data?.results || []).map((entry) => {
                    const details = entry.details ? JSON.stringify(entry.details) : "";
                    return (
                      <TableRow key={entry.id} hover>
                        <TableCell sx={{ whiteSpace: "nowrap" }}>{formatDateTime(entry.created_at)}</TableCell>
                        <TableCell>{entry.actor_name || "System"}</TableCell>
                        <TableCell>
                          <Typography variant="body2" fontWeight={600}>
                            {entry.action}
                          </Typography>
                        </TableCell>
                        <TableCell>
                          {entry.entity_type}
                          {entry.entity_id ? ` #${entry.entity_id}` : ""}
                        </TableCell>
                        <TableCell>{entry.document_reference || "-"}</TableCell>
                        <TableCell>{entry.ip_address || "-"}</TableCell>
                        <TableCell sx={{ maxWidth: 320 }}>
                          {details.length > 80 ? (
                            <Tooltip title={<span style={{ whiteSpace: "pre-wrap" }}>{details}</span>}>
                              <Typography variant="caption" noWrap display="block">
                                {details}
                              </Typography>
                            </Tooltip>
                          ) : (
                            <Typography variant="caption">{details}</Typography>
                          )}
                        </TableCell>
                      </TableRow>
                    );
                  })}
                  {(logs.data?.results || []).length === 0 && (
                    <TableRow>
                      <TableCell colSpan={7} align="center" sx={{ py: 5, color: "text.secondary" }}>
                        No audit entries match the filters.
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>
              <TablePagination
                component="div"
                count={logs.data?.count || 0}
                page={page}
                onPageChange={(_, next) => setPage(next)}
                rowsPerPage={pageSize}
                onRowsPerPageChange={(event) => {
                  setPageSize(Number(event.target.value));
                  setPage(0);
                }}
                rowsPerPageOptions={[25, 50, 100]}
              />
            </>
          )}
        </CardContent>
      </Card>
    </>
  );
}
