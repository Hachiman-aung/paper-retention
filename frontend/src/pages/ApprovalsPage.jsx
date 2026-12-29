import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Grid,
  MenuItem,
  Stack,
  Tab,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Tabs,
  TextField,
  Typography,
} from "@mui/material";
import { CheckSquare } from "lucide-react";
import api, { getErrorMessage } from "../api/client";
import { endpoints } from "../api/endpoints";
import PageHeader from "../components/PageHeader";
import StatusChip from "../components/StatusChip";
import RetentionSuggestion from "../components/RetentionSuggestion";
import EmptyState from "../components/EmptyState";
import { formatDateTime, titleCase } from "../utils/format";
import { useToast } from "../app/ToastProvider";
import { useAuth } from "../features/auth/AuthContext";

const BASIS_OPTIONS = [
  ["business", "Business"],
  ["legal", "Legal"],
  ["contractual", "Contractual"],
  ["regulatory", "Regulatory"],
  ["other", "Other"],
];

function DecisionDialog({ approval, open, onClose }) {
  const queryClient = useQueryClient();
  const { notify } = useToast();
  const [decision, setDecision] = useState("approved");
  const [comment, setComment] = useState("");
  const [years, setYears] = useState("");
  const [basis, setBasis] = useState("");
  const [justification, setJustification] = useState("");
  const [startDate, setStartDate] = useState("");
  const [error, setError] = useState("");

  const { data: doc } = useQuery({
    queryKey: ["document", approval?.document, "approval"],
    queryFn: async () => (await api.get(`${endpoints.documents}${approval.document}/`)).data,
    enabled: open && Boolean(approval?.document),
  });

  useEffect(() => {
    if (!open || !doc) {
      return;
    }
    setDecision("approved");
    setComment("");
    setYears(doc.actual_retention_years || "");
    setBasis(doc.retention_basis_type || "");
    setJustification(doc.retention_basis_justification || "");
    setStartDate(doc.retention_start_date || "");
    setError("");
  }, [open, doc]);

  const mutation = useMutation({
    mutationFn: (payload) => api.post(`${endpoints.approvals}${approval.id}/decide/`, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["approvals"] });
      queryClient.invalidateQueries({ queryKey: ["document"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      queryClient.invalidateQueries({ queryKey: ["retention"] });
      queryClient.invalidateQueries({ queryKey: ["documents"] });
      notify(decision === "approved" ? "Approval recorded." : `Decision recorded: ${decision}.`);
      onClose();
    },
    onError: (mutationError) => setError(getErrorMessage(mutationError)),
  });

  if (!approval) {
    return null;
  }

  const submit = () => {
    setError("");
    const payload = { decision, comment };
    if (decision === "approved" && years && basis && justification.trim()) {
      payload.actual_retention_years = Number(years);
      payload.retention_basis_type = basis;
      payload.retention_basis_justification = justification;
      payload.retention_start_date = startDate || null;
    }
    if (decision !== "approved" && !comment.trim()) {
      setError("A reason is required when rejecting or returning.");
      return;
    }
    mutation.mutate(payload);
  };

  return (
    <Dialog open={open} onClose={mutation.isPending ? undefined : onClose} maxWidth="md" fullWidth>
      <DialogTitle>
        Review {approval.document_reference} · {approval.step_name}
      </DialogTitle>
      <DialogContent>
        <Stack spacing={2} mt={1}>
          {error && <Alert severity="error">{error}</Alert>}
          <Typography variant="subtitle1">{approval.document_title}</Typography>
          <Typography variant="body2" color="text.secondary">
            {approval.document_department} · assigned to {approval.assignee_role_name}
          </Typography>
          <RetentionSuggestion display={approval.suggested_retention_display} />
          <TextField select label="Decision" value={decision} onChange={(event) => setDecision(event.target.value)} fullWidth>
            <MenuItem value="approved">Approve</MenuItem>
            <MenuItem value="rejected">Reject</MenuItem>
            <MenuItem value="returned">Return for correction</MenuItem>
          </TextField>
          <TextField
            label="Comment"
            value={comment}
            onChange={(event) => setComment(event.target.value)}
            multiline
            minRows={2}
            fullWidth
            helperText={decision === "approved" ? "Optional for approval." : "Required when rejecting or returning."}
          />
          {decision === "approved" && (
            <Box>
              <Typography variant="subtitle2" mb={1}>
                Retention confirmation
              </Typography>
              <Alert severity="info" sx={{ mb: 2 }}>
                Actual retention must be confirmed before final approval. Your entry here is separate from the
                suggested retention shown above and requires a documented basis.
              </Alert>
              <Grid container spacing={2}>
                <Grid item xs={12} sm={4}>
                  <TextField
                    label="Years"
                    type="number"
                    inputProps={{ min: 1 }}
                    value={years}
                    onChange={(event) => setYears(event.target.value)}
                    fullWidth
                  />
                </Grid>
                <Grid item xs={12} sm={4}>
                  <TextField select label="Basis" value={basis} onChange={(event) => setBasis(event.target.value)} fullWidth>
                    {BASIS_OPTIONS.map(([value, label]) => (
                      <MenuItem key={value} value={value}>
                        {label}
                      </MenuItem>
                    ))}
                  </TextField>
                </Grid>
                <Grid item xs={12} sm={4}>
                  <TextField
                    label="Start date"
                    type="date"
                    InputLabelProps={{ shrink: true }}
                    value={startDate}
                    onChange={(event) => setStartDate(event.target.value)}
                    fullWidth
                  />
                </Grid>
                <Grid item xs={12}>
                  <TextField
                    label="Basis justification"
                    value={justification}
                    onChange={(event) => setJustification(event.target.value)}
                    multiline
                    minRows={2}
                    fullWidth
                  />
                </Grid>
              </Grid>
            </Box>
          )}
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={mutation.isPending}>
          Cancel
        </Button>
        <Button
          variant="contained"
          color={decision === "approved" ? "primary" : decision === "rejected" ? "error" : "warning"}
          onClick={submit}
          disabled={mutation.isPending}
        >
          {mutation.isPending ? <CircularProgress size={20} color="inherit" /> : titleCase(decision)}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

export default function ApprovalsPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const [tab, setTab] = useState(0);
  const [selected, setSelected] = useState(null);

  const pending = useQuery({
    queryKey: ["approvals", "mine"],
    queryFn: async () => (await api.get(endpoints.approvals, { params: { mine: 1, page_size: 100 } })).data,
  });

  const activity = useQuery({
    queryKey: ["approvals", "activity"],
    queryFn: async () => (await api.get(endpoints.approvals, { params: { page_size: 100 } })).data,
    enabled: tab === 1,
  });

  const pendingRows = pending.data?.results || [];
  const activityRows = (activity.data?.results || []).filter(
    (row) => row.decision !== "pending" && row.decided_by === user?.id
  );

  return (
    <>
      <PageHeader
        title="Approvals"
        subtitle="Review records assigned to your role. Final approval requires confirming the actual retention period."
      />
      <Card>
        <Tabs value={tab} onChange={(_, value) => setTab(value)} sx={{ px: 2, borderBottom: 1, borderColor: "divider" }}>
          <Tab label={`Awaiting my action (${pendingRows.length})`} />
          <Tab label="My decisions" />
        </Tabs>
        <CardContent>
          {tab === 0 && (
            <>
              {pending.isLoading && (
                <Box display="flex" justifyContent="center" py={5}>
                  <CircularProgress />
                </Box>
              )}
              {!pending.isLoading && pendingRows.length === 0 && (
                <EmptyState title="No approvals waiting" description="Records assigned to your role will appear here." />
              )}
              {pendingRows.length > 0 && (
                <Table size="small" sx={{ minWidth: 900 }}>
                  <TableHead>
                    <TableRow>
                      <TableCell>Reference</TableCell>
                      <TableCell>Title</TableCell>
                      <TableCell>Department</TableCell>
                      <TableCell>Step</TableCell>
                      <TableCell>Suggested retention</TableCell>
                      <TableCell align="right">Action</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {pendingRows.map((row) => (
                      <TableRow key={row.id} hover>
                        <TableCell sx={{ fontWeight: 600 }}>{row.document_reference}</TableCell>
                        <TableCell>
                          <Button
                            size="small"
                            sx={{ p: 0, textTransform: "none", textAlign: "left" }}
                            onClick={() => navigate(`/documents/${row.document}`)}
                          >
                            {row.document_title}
                          </Button>
                        </TableCell>
                        <TableCell>{row.document_department}</TableCell>
                        <TableCell>{row.step_name}</TableCell>
                        <TableCell>{row.suggested_retention_display || "Not specified"}</TableCell>
                        <TableCell align="right">
                          <Button size="small" variant="contained" startIcon={<CheckSquare size={16} />} onClick={() => setSelected(row)}>
                            Review
                          </Button>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </>
          )}

          {tab === 1 && (
            <>
              {activity.isLoading && (
                <Box display="flex" justifyContent="center" py={5}>
                  <CircularProgress />
                </Box>
              )}
              {!activity.isLoading && activityRows.length === 0 && (
                <EmptyState title="No decisions recorded" description="Your approvals, rejections and returns appear here." />
              )}
              {activityRows.length > 0 && (
                <Table size="small" sx={{ minWidth: 900 }}>
                  <TableHead>
                    <TableRow>
                      <TableCell>Reference</TableCell>
                      <TableCell>Title</TableCell>
                      <TableCell>Step</TableCell>
                      <TableCell>Decision</TableCell>
                      <TableCell>Comment</TableCell>
                      <TableCell>Decided</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {activityRows.map((row) => (
                      <TableRow
                        key={row.id}
                        hover
                        sx={{ cursor: "pointer" }}
                        onClick={() => navigate(`/documents/${row.document}`)}
                      >
                        <TableCell sx={{ fontWeight: 600 }}>{row.document_reference}</TableCell>
                        <TableCell>{row.document_title}</TableCell>
                        <TableCell>{row.step_name}</TableCell>
                        <TableCell>
                          <StatusChip
                            value={row.decision === "approved" ? "approved" : row.decision === "rejected" ? "rejected" : "returned"}
                            label={row.decision_label}
                          />
                        </TableCell>
                        <TableCell>{row.comment || "-"}</TableCell>
                        <TableCell>{formatDateTime(row.decided_at)}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </>
          )}
        </CardContent>
      </Card>
      <DecisionDialog approval={selected} open={Boolean(selected)} onClose={() => setSelected(null)} />
    </>
  );
}
