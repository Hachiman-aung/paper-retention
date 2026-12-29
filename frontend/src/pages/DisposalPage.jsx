import { useEffect, useRef, useState } from "react";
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
import { Check, FileWarning, Trash2, X } from "lucide-react";
import dayjs from "dayjs";
import api, { getErrorMessage } from "../api/client";
import { endpoints } from "../api/endpoints";
import PageHeader from "../components/PageHeader";
import StatusChip from "../components/StatusChip";
import EmptyState from "../components/EmptyState";
import { formatDate, formatDateTime } from "../utils/format";
import { useToast } from "../app/ToastProvider";
import { useAuth } from "../features/auth/AuthContext";
import { can } from "../utils/permissions";

function RequestDialog({ document: doc, open, onClose }) {
  const queryClient = useQueryClient();
  const { notify } = useToast();
  const [reason, setReason] = useState("");
  const [supporting, setSupporting] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (open) {
      setReason("");
      setSupporting("");
      setError("");
    }
  }, [open]);

  if (!doc) {
    return null;
  }

  const submit = async () => {
    setBusy(true);
    setError("");
    try {
      await api.post(`${endpoints.documents}${doc.id}/request-disposal/`, {
        reason,
        supporting_info: supporting,
      });
      notify(`Disposal requested for ${doc.reference_number}.`);
      queryClient.invalidateQueries({ queryKey: ["disposal"] });
      queryClient.invalidateQueries({ queryKey: ["documents"] });
      queryClient.invalidateQueries({ queryKey: ["document"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      onClose();
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Dialog open={open} onClose={busy ? undefined : onClose} maxWidth="sm" fullWidth>
      <DialogTitle>Request disposal · {doc.reference_number}</DialogTitle>
      <DialogContent>
        <Stack spacing={2} mt={1}>
          {error && <Alert severity="error">{error}</Alert>}
          <Typography variant="body2">
            {doc.title} · {doc.department?.name}
          </Typography>
          <Alert severity="warning">
            A request starts a separate approval. The record is not destroyed until an independent approver
            authorises disposal and the destruction record is completed.
          </Alert>
          <TextField
            label="Reason for disposal"
            value={reason}
            onChange={(event) => setReason(event.target.value)}
            multiline
            minRows={2}
            fullWidth
          />
          <TextField
            label="Supporting information"
            value={supporting}
            onChange={(event) => setSupporting(event.target.value)}
            multiline
            minRows={2}
            fullWidth
          />
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={busy}>
          Cancel
        </Button>
        <Button variant="contained" color="warning" onClick={submit} disabled={busy || !reason.trim()}>
          Submit request
        </Button>
      </DialogActions>
    </Dialog>
  );
}

function DecisionDialog({ request, approve, open, onClose }) {
  const queryClient = useQueryClient();
  const { notify } = useToast();
  const [reason, setReason] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (open) {
      setReason("");
      setError("");
    }
  }, [open]);

  if (!request) {
    return null;
  }

  const submit = async () => {
    setBusy(true);
    setError("");
    try {
      await api.post(`${endpoints.disposalRequests}${request.id}/decide/`, { approve, reason });
      notify(`Disposal ${approve ? "approved" : "rejected"}.`);
      queryClient.invalidateQueries({ queryKey: ["disposal"] });
      queryClient.invalidateQueries({ queryKey: ["documents"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      onClose();
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Dialog open={open} onClose={busy ? undefined : onClose} maxWidth="sm" fullWidth>
      <DialogTitle>
        {approve ? "Approve" : "Reject"} disposal · {request.document_reference}
      </DialogTitle>
      <DialogContent>
        <Stack spacing={2} mt={1}>
          {error && <Alert severity="error">{error}</Alert>}
          <Typography variant="body2">{request.document_title}</Typography>
          <Typography variant="body2" color="text.secondary">
            Requested by {request.requested_by_name}: {request.reason}
          </Typography>
          {request.supporting_info && (
            <Typography variant="body2" color="text.secondary">
              Supporting information: {request.supporting_info}
            </Typography>
          )}
          <Alert severity={approve ? "warning" : "info"}>
            {approve
              ? "Approving authorises destruction. A destruction record with evidence is still required."
              : "The record will remain approved and in the retention register."}
          </Alert>
          <TextField
            label="Decision reason"
            value={reason}
            onChange={(event) => setReason(event.target.value)}
            multiline
            minRows={2}
            fullWidth
          />
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={busy}>
          Cancel
        </Button>
        <Button
          variant="contained"
          color={approve ? "error" : "inherit"}
          onClick={submit}
          disabled={busy || !reason.trim()}
        >
          {approve ? "Approve disposal" : "Reject request"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

function DestructionDialog({ request, open, onClose }) {
  const queryClient = useQueryClient();
  const { notify } = useToast();
  const fileInput = useRef(null);
  const [evidence, setEvidence] = useState(null);
  const [values, setValues] = useState({
    destruction_date: dayjs().format("YYYY-MM-DD"),
    responsible_person: "",
    authorization_reference: "",
    notes: "",
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (open) {
      setValues({
        destruction_date: dayjs().format("YYYY-MM-DD"),
        responsible_person: "",
        authorization_reference: "",
        notes: "",
      });
      setEvidence(null);
      setError("");
    }
  }, [open]);

  if (!request) {
    return null;
  }

  const set = (key) => (event) => setValues((current) => ({ ...current, [key]: event.target.value }));

  const submit = async () => {
    setBusy(true);
    setError("");
    try {
      const formData = new FormData();
      formData.append("disposal_request", request.id);
      formData.append("destruction_date", values.destruction_date);
      formData.append("responsible_person", values.responsible_person);
      formData.append("authorization_reference", values.authorization_reference);
      formData.append("notes", values.notes);
      if (evidence) {
        formData.append("evidence", evidence);
      }
      await api.post(endpoints.destructionRecords, formData);
      notify("Destruction recorded. The record is now closed.");
      queryClient.invalidateQueries({ queryKey: ["disposal"] });
      queryClient.invalidateQueries({ queryKey: ["documents"] });
      queryClient.invalidateQueries({ queryKey: ["retention"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      onClose();
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Dialog open={open} onClose={busy ? undefined : onClose} maxWidth="sm" fullWidth>
      <DialogTitle>Record destruction · {request.document_reference}</DialogTitle>
      <DialogContent>
        <Stack spacing={2} mt={1}>
          {error && <Alert severity="error">{error}</Alert>}
          <Alert severity="info">
            Final step. Destruction records are immutable and the document will be closed.
          </Alert>
          <TextField
            label="Destruction date"
            type="date"
            InputLabelProps={{ shrink: true }}
            value={values.destruction_date}
            onChange={set("destruction_date")}
            fullWidth
          />
          <TextField
            label="Responsible person"
            value={values.responsible_person}
            onChange={set("responsible_person")}
            fullWidth
          />
          <TextField
            label="Authorization reference"
            value={values.authorization_reference}
            onChange={set("authorization_reference")}
            fullWidth
          />
          <TextField label="Notes" value={values.notes} onChange={set("notes")} multiline minRows={2} fullWidth />
          <input
            ref={fileInput}
            hidden
            type="file"
            onChange={(event) => setEvidence(event.target.files?.[0] || null)}
          />
          <Button variant="outlined" onClick={() => fileInput.current?.click()}>
            {evidence ? evidence.name : "Attach destruction evidence"}
          </Button>
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={busy}>
          Cancel
        </Button>
        <Button
          variant="contained"
          color="error"
          onClick={submit}
          disabled={
            busy ||
            !values.responsible_person.trim() ||
            !values.authorization_reference.trim() ||
            !values.destruction_date
          }
        >
          Record destruction
        </Button>
      </DialogActions>
    </Dialog>
  );
}

export default function DisposalPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const today = dayjs().format("YYYY-MM-DD");
  const [tab, setTab] = useState(0);
  const [requestDoc, setRequestDoc] = useState(null);
  const [decision, setDecision] = useState(null);
  const [destruction, setDestruction] = useState(null);

  const requests = useQuery({
    queryKey: ["disposal", "requests"],
    queryFn: async () => (await api.get(endpoints.disposalRequests, { params: { page_size: 200 } })).data,
  });

  const eligible = useQuery({
    queryKey: ["disposal", "eligible"],
    queryFn: async () =>
      (
        await api.get(endpoints.documents, {
          params: { status: "approved", legal_hold: "false", review_before: today, page_size: 100 },
        })
      ).data,
    enabled: tab === 1,
  });

  const destructions = useQuery({
    queryKey: ["disposal", "destructions"],
    queryFn: async () => (await api.get(endpoints.destructionRecords, { params: { page_size: 200 } })).data,
    enabled: tab === 2,
  });

  const canDecide = can(user, "disposal.approve");
  const canRequest = can(user, "disposal.request");
  const canRecord = can(user, "destruction.record");

  return (
    <>
      <PageHeader
        title="Disposal"
        subtitle="Disposal is independently approved, then destruction is recorded with evidence. Legal holds block disposal."
      />
      <Card>
        <Tabs value={tab} onChange={(_, value) => setTab(value)} sx={{ px: 2, borderBottom: 1, borderColor: "divider" }}>
          <Tab label="Requests" />
          <Tab label="Eligible records" />
          <Tab label="Destruction records" />
        </Tabs>
        <CardContent>
          {tab === 0 && (
            <>
              {requests.isLoading && (
                <Box display="flex" justifyContent="center" py={5}>
                  <CircularProgress />
                </Box>
              )}
              {!requests.isLoading && (requests.data?.results || []).length === 0 && (
                <EmptyState title="No disposal requests" description="Eligible records can be submitted for disposal review." />
              )}
              {(requests.data?.results || []).length > 0 && (
                <Table size="small" sx={{ minWidth: 1000 }}>
                  <TableHead>
                    <TableRow>
                      <TableCell>Reference</TableCell>
                      <TableCell>Title</TableCell>
                      <TableCell>Requested by</TableCell>
                      <TableCell>Reason</TableCell>
                      <TableCell>Status</TableCell>
                      <TableCell>Decision</TableCell>
                      <TableCell align="right">Actions</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {(requests.data?.results || []).map((row) => (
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
                        <TableCell>{row.requested_by_name}</TableCell>
                        <TableCell sx={{ maxWidth: 240 }}>{row.reason}</TableCell>
                        <TableCell>
                          <StatusChip value={row.status} label={row.status_label} />
                        </TableCell>
                        <TableCell>
                          <Typography variant="body2">{row.decided_by_name || "-"}</Typography>
                          <Typography variant="caption" color="text.secondary">
                            {row.decided_at ? formatDateTime(row.decided_at) : "Awaiting decision"}
                          </Typography>
                        </TableCell>
                        <TableCell align="right">
                          <Stack direction="row" spacing={1} justifyContent="flex-end">
                            {row.status === "pending" && canDecide && (
                              <>
                                <Button
                                  size="small"
                                  color="success"
                                  variant="outlined"
                                  startIcon={<Check size={14} />}
                                  onClick={() => setDecision({ request: row, approve: true })}
                                >
                                  Approve
                                </Button>
                                <Button
                                  size="small"
                                  color="error"
                                  variant="outlined"
                                  startIcon={<X size={14} />}
                                  onClick={() => setDecision({ request: row, approve: false })}
                                >
                                  Reject
                                </Button>
                              </>
                            )}
                            {row.status === "approved" && canRecord && row.document_detail?.status !== "closed" && (
                              <Button
                                size="small"
                                color="error"
                                startIcon={<Trash2 size={14} />}
                                onClick={() => setDestruction(row)}
                              >
                                Record destruction
                              </Button>
                            )}
                          </Stack>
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
              {eligible.isLoading && (
                <Box display="flex" justifyContent="center" py={5}>
                  <CircularProgress />
                </Box>
              )}
              {!eligible.isLoading && (eligible.data?.results || []).length === 0 && (
                <EmptyState title="No eligible records" description="Records appear when their review date is reached and no legal hold applies." />
              )}
              {(eligible.data?.results || []).length > 0 && (
                <Table size="small" sx={{ minWidth: 900 }}>
                  <TableHead>
                    <TableRow>
                      <TableCell>Reference</TableCell>
                      <TableCell>Title</TableCell>
                      <TableCell>Department</TableCell>
                      <TableCell>Review date</TableCell>
                      <TableCell align="right">Action</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {(eligible.data?.results || []).map((row) => (
                      <TableRow key={row.id} hover>
                        <TableCell sx={{ fontWeight: 600 }}>{row.reference_number}</TableCell>
                        <TableCell>{row.title}</TableCell>
                        <TableCell>{row.department?.name}</TableCell>
                        <TableCell>{formatDate(row.retention_review_date)}</TableCell>
                        <TableCell align="right">
                          {canRequest && (
                            <Button
                              size="small"
                              variant="outlined"
                              color="warning"
                              startIcon={<FileWarning size={14} />}
                              onClick={() => setRequestDoc(row)}
                            >
                              Request disposal
                            </Button>
                          )}
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </>
          )}

          {tab === 2 && (
            <>
              {destructions.isLoading && (
                <Box display="flex" justifyContent="center" py={5}>
                  <CircularProgress />
                </Box>
              )}
              {!destructions.isLoading && (destructions.data?.results || []).length === 0 && (
                <EmptyState title="No destruction records" description="Completed destructions and their evidence are listed here." />
              )}
              {(destructions.data?.results || []).length > 0 && (
                <Table size="small" sx={{ minWidth: 1000 }}>
                  <TableHead>
                    <TableRow>
                      <TableCell>Reference</TableCell>
                      <TableCell>Title</TableCell>
                      <TableCell>Destruction date</TableCell>
                      <TableCell>Responsible</TableCell>
                      <TableCell>Authorization</TableCell>
                      <TableCell>Evidence</TableCell>
                      <TableCell>Recorded by</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {(destructions.data?.results || []).map((row) => (
                      <TableRow key={row.id} hover>
                        <TableCell sx={{ fontWeight: 600 }}>{row.document_reference}</TableCell>
                        <TableCell>{row.document_title}</TableCell>
                        <TableCell>{formatDate(row.destruction_date)}</TableCell>
                        <TableCell>{row.responsible_person}</TableCell>
                        <TableCell>{row.authorization_reference}</TableCell>
                        <TableCell>
                          {row.evidence_url ? (
                            <Button size="small" href={row.evidence_url} target="_blank" rel="noopener noreferrer">
                              View
                            </Button>
                          ) : (
                            "-"
                          )}
                        </TableCell>
                        <TableCell>{row.created_by_name}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </>
          )}
        </CardContent>
      </Card>

      <RequestDialog document={requestDoc} open={Boolean(requestDoc)} onClose={() => setRequestDoc(null)} />
      <DecisionDialog
        request={decision?.request}
        approve={decision?.approve}
        open={Boolean(decision)}
        onClose={() => setDecision(null)}
      />
      <DestructionDialog request={destruction} open={Boolean(destruction)} onClose={() => setDestruction(null)} />
    </>
  );
}
