import { useDeferredValue, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Box,
  Button,
  Card,
  CardContent,
  CircularProgress,
  Grid,
  MenuItem,
  Stack,
  Table,
  TableBody,
  TableCell,
  TablePagination,
  TableRow,
  TableHead,
  TextField,
  Typography,
} from "@mui/material";
import { Download, Plus, Search } from "lucide-react";
import api from "../api/client";
import { endpoints } from "../api/endpoints";
import PageHeader from "../components/PageHeader";
import StatusChip from "../components/StatusChip";
import { useAuth } from "../features/auth/AuthContext";
import { can } from "../utils/permissions";
import { formatDate } from "../utils/format";
import { useToast } from "../app/ToastProvider";

const STATUS_OPTIONS = [
  ["draft", "Draft"],
  ["pending_approval", "Pending approval"],
  ["returned", "Returned"],
  ["approved", "Approved"],
  ["rejected", "Rejected"],
  ["disposal_requested", "Disposal requested"],
  ["disposal_approved", "Disposal approved"],
  ["closed", "Closed"],
];

export default function DocumentsPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { notify } = useToast();
  const [search, setSearch] = useState("");
  const deferredSearch = useDeferredValue(search);
  const [status, setStatus] = useState("");
  const [department, setDepartment] = useState("");
  const [mainType, setMainType] = useState("");
  const [classification, setClassification] = useState("");
  const [page, setPage] = useState(0);
  const [pageSize, setPageSize] = useState(25);
  const [exporting, setExporting] = useState(false);

  const parameters = {
    page: page + 1,
    page_size: pageSize,
    search: deferredSearch || undefined,
    status: status || undefined,
    department: department || undefined,
    main_type: mainType || undefined,
    classification: classification || undefined,
  };

  const documents = useQuery({
    queryKey: ["documents", parameters],
    queryFn: async () => (await api.get(endpoints.documents, { params: parameters })).data,
  });

  const reference = useQuery({
    queryKey: ["reference-data"],
    queryFn: async () => {
      const [departments, types, classifications] = await Promise.all([
        api.get(endpoints.departments, { params: { page_size: 200 } }),
        api.get(endpoints.documentTypes, { params: { page_size: 200 } }),
        api.get(endpoints.classifications, { params: { page_size: 200 } }),
      ]);
      return {
        departments: departments.data.results,
        types: types.data.results,
        classifications: classifications.data.results,
      };
    },
    staleTime: 5 * 60_000,
  });

  const exportCsv = async () => {
    setExporting(true);
    try {
      const response = await api.get(endpoints.documentExport, { responseType: "blob" });
      const url = URL.createObjectURL(response.data);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = "document-register.csv";
      anchor.click();
      URL.revokeObjectURL(url);
      notify("Document register exported.");
    } catch {
      notify("Export failed.", "error");
    } finally {
      setExporting(false);
    }
  };

  return (
    <>
      <PageHeader
        title="Document register"
        subtitle="Search and open records registered across the organisation."
        actions={
          <>
            <Button variant="outlined" startIcon={<Download size={16} />} onClick={exportCsv} disabled={exporting}>
              Export CSV
            </Button>
            {can(user, "document.create") && (
              <Button variant="contained" startIcon={<Plus size={16} />} onClick={() => navigate("/documents/new")}>
                Register document
              </Button>
            )}
          </>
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
                placeholder="Reference, title or submitter"
              />
            </Grid>
            <Grid item xs={6} md={2}>
              <TextField select fullWidth size="small" label="Status" value={status} onChange={(event) => { setStatus(event.target.value); setPage(0); }}>
                <MenuItem value="">All</MenuItem>
                {STATUS_OPTIONS.map(([value, label]) => (
                  <MenuItem key={value} value={value}>
                    {label}
                  </MenuItem>
                ))}
              </TextField>
            </Grid>
            <Grid item xs={6} md={2}>
              <TextField select fullWidth size="small" label="Department" value={department} onChange={(event) => { setDepartment(event.target.value); setPage(0); }}>
                <MenuItem value="">All</MenuItem>
                {(reference.data?.departments || []).map((item) => (
                  <MenuItem key={item.id} value={item.id}>
                    {item.name}
                  </MenuItem>
                ))}
              </TextField>
            </Grid>
            <Grid item xs={6} md={2}>
              <TextField select fullWidth size="small" label="Type" value={mainType} onChange={(event) => { setMainType(event.target.value); setPage(0); }}>
                <MenuItem value="">All</MenuItem>
                {(reference.data?.types || []).map((item) => (
                  <MenuItem key={item.id} value={item.id}>
                    {item.name}
                  </MenuItem>
                ))}
              </TextField>
            </Grid>
            <Grid item xs={6} md={2}>
              <TextField select fullWidth size="small" label="Classification" value={classification} onChange={(event) => { setClassification(event.target.value); setPage(0); }}>
                <MenuItem value="">All</MenuItem>
                {(reference.data?.classifications || []).map((item) => (
                  <MenuItem key={item.id} value={item.id}>
                    {item.name}
                  </MenuItem>
                ))}
              </TextField>
            </Grid>
          </Grid>

          {documents.isLoading ? (
            <Box display="flex" justifyContent="center" py={6}>
              <CircularProgress />
            </Box>
          ) : (
            <>
              <Table size="small" sx={{ minWidth: 950 }}>
                <TableHead>
                  <TableRow>
                    <TableCell>Reference</TableCell>
                    <TableCell>Title</TableCell>
                    <TableCell>Department</TableCell>
                    <TableCell>Type / subtype</TableCell>
                    <TableCell>Classification</TableCell>
                    <TableCell>Status</TableCell>
                    <TableCell>Retention</TableCell>
                    <TableCell>Legal hold</TableCell>
                    <TableCell>Registered</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {(documents.data?.results || []).map((document) => (
                    <TableRow
                      key={document.id}
                      hover
                      sx={{ cursor: "pointer" }}
                      onClick={() => navigate(`/documents/${document.id}`)}
                    >
                      <TableCell sx={{ whiteSpace: "nowrap", fontWeight: 600 }}>{document.reference_number}</TableCell>
                      <TableCell>{document.title}</TableCell>
                      <TableCell>{document.department?.name}</TableCell>
                      <TableCell>
                        <Typography variant="body2">{document.main_type_name}</Typography>
                        <Typography variant="caption" color="text.secondary">
                          {document.subtype_name || "-"}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Stack spacing={0.5} alignItems="flex-start">
                          <Typography variant="body2">{document.classification_name}</Typography>
                          <StatusChip value={document.sensitivity} label={document.sensitivity} />
                        </Stack>
                      </TableCell>
                      <TableCell>
                        <StatusChip value={document.status} label={document.status_label} />
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2">
                          {document.retention_status ? document.retention_status_label : "Not configured"}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          {document.retention_review_date ? `Review ${formatDate(document.retention_review_date)}` : document.suggested_retention_display || "-"}
                        </Typography>
                      </TableCell>
                      <TableCell>{document.legal_hold ? <StatusChip value="critical" label="On hold" /> : "-"}</TableCell>
                      <TableCell>{formatDate(document.created_at)}</TableCell>
                    </TableRow>
                  ))}
                  {(documents.data?.results || []).length === 0 && (
                    <TableRow>
                      <TableCell colSpan={9} align="center" sx={{ py: 5, color: "text.secondary" }}>
                        No documents match the selected filters.
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>
              <TablePagination
                component="div"
                count={documents.data?.count || 0}
                page={page}
                onPageChange={(_, next) => setPage(next)}
                rowsPerPage={pageSize}
                onRowsPerPageChange={(event) => {
                  setPageSize(Number(event.target.value));
                  setPage(0);
                }}
                rowsPerPageOptions={[10, 25, 50, 100]}
              />
            </>
          )}
        </CardContent>
      </Card>
    </>
  );
}
