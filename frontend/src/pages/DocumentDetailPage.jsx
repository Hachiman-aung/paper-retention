import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  Grid,
  IconButton,
  MenuItem,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  TextField,
  Tooltip,
  Typography,
} from "@mui/material";
import {
  ArrowLeft,
  Download,
  FileUp,
  Gavel,
  LockKeyhole,
  PauseCircle,
  PlayCircle,
  Send,
  Timer,
  Trash2,
} from "lucide-react";
import api, { getErrorMessage } from "../api/client";
import { endpoints } from "../api/endpoints";
import PageHeader from "../components/PageHeader";
import StatusChip from "../components/StatusChip";
import RetentionSuggestion from "../components/RetentionSuggestion";
import { formatBytes, formatDate, formatDateTime, titleCase } from "../utils/format";
import { useToast } from "../app/ToastProvider";
import { useAuth } from "../features/auth/AuthContext";

const BASIS_OPTIONS = [
  ["business", "Business"],
  ["legal", "Legal"],
  ["contractual", "Contractual"],
  ["regulatory", "Regulatory"],
  ["other", "Other"],
];

function DetailRow({ label, children }) {
  if (children === undefined || children === null || children === "") {
    return null;
  }
  return (
    <Grid item xs={12} sm={6}>
      <Typography variant="caption" color="text.secondary">
        {label}
      </Typography>
      <Typography variant="body2" component="div">
        {children}
      </Typography>
    </Grid>
  );
}

function ActionDialog({ mode, document: doc, open, onClose, onSaved }) {
  const { notify } = useToast();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [values, setValues] = useState({});

  useEffect(() => {
    if (!open || !doc) {
      return;
    }
    setError("");
    setValues({
      years: doc.actual_retention_years || doc.suggested_retention_years || "",
      basis: doc.retention_basis_type || "",
      justification: doc.retention_basis_justification || "",
      startDate: doc.retention_start_date || "",
      reason: "",
      additionalYears: 1,
      supporting: "",
    });
  }, [open, doc, mode]);

  if (!doc) {
    return null;
  }

  const config = {
    retention: { title: doc.actual_retention_years ? "Change retention" : "Confirm retention" },
    extend: { title: "Extend retention" },
    legal: { title: doc.legal_hold ? "Release legal hold" : "Place legal hold" },
    end: { title: "End retention" },
    disposal: { title: "Request disposal" },
  }[mode] || { title: "" };

  const set = (key) => (event) => setValues((current) => ({ ...current, [key]: event.target.value }));

  const submit = async () => {
    setBusy(true);
    setError("");
    try {
      if (mode === "retention") {
        await api.post(`${endpoints.documents}${doc.id}/set-retention/`, {
          actual_retention_years: Number(values.years),
          retention_basis_type: values.basis,
          retention_basis_justification: values.justification,
          retention_start_date: values.startDate || null,
          reason: values.reason || "",
        });
      } else if (mode === "extend") {
        await api.post(`${endpoints.documents}${doc.id}/extend-retention/`, {
          additional_years: Number(values.additionalYears),
          reason: values.reason,
        });
      } else if (mode === "legal") {
        await api.post(`${endpoints.documents}${doc.id}/legal-hold/`, {
          held: !doc.legal_hold,
          reason: values.reason,
        });
      } else if (mode === "end") {
        await api.post(`${endpoints.documents}${doc.id}/end-retention/`, { reason: values.reason });
      } else if (mode === "disposal") {
        await api.post(`${endpoints.documents}${doc.id}/request-disposal/`, {
          reason: values.reason,
          supporting_info: values.supporting,
        });
      }
      notify("Document updated.");
      onSaved();
      onClose();
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setBusy(false);
    }
  };

  const disabled =
    busy ||
    (mode === "retention" &&
      (!values.years || !values.basis || !values.justification?.trim())) ||
    (["extend", "legal", "end", "disposal"].includes(mode) && !values.reason?.trim());

  return (
    <Dialog open={open} onClose={busy ? undefined : onClose} maxWidth="sm" fullWidth>
      <DialogTitle>{config.title}</DialogTitle>
      <DialogContent>
        <Stack spacing={2} mt={1}>
          {error && <Alert severity="error">{error}</Alert>}
          {mode === "retention" && (
            <>
              <RetentionSuggestion display={doc.suggested_retention_display} />
              <TextField
                label="Retention period (years)"
                type="number"
                inputProps={{ min: 1, max: 200 }}
                value={values.years}
                onChange={set("years")}
                fullWidth
              />
              <TextField select label="Basis" value={values.basis} onChange={set("basis")} fullWidth>
                {BASIS_OPTIONS.map(([value, label]) => (
                  <MenuItem key={value} value={value}>
                    {label}
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                label="Basis justification"
                value={values.justification}
                onChange={set("justification")}
                multiline
                minRows={2}
                fullWidth
                helperText="State the business, legal, contractual or regulatory basis for this period."
              />
              <TextField
                label="Retention start date"
                type="date"
                InputLabelProps={{ shrink: true }}
                value={values.startDate}
                onChange={set("startDate")}
                fullWidth
              />
              <TextField label="Change reason" value={values.reason} onChange={set("reason")} fullWidth />
            </>
          )}
          {mode === "extend" && (
            <>
              <TextField
                label="Additional years"
                type="number"
                inputProps={{ min: 1, max: 200 }}
                value={values.additionalYears}
                onChange={set("additionalYears")}
                fullWidth
              />
              <TextField label="Reason" value={values.reason} onChange={set("reason")} multiline minRows={2} fullWidth />
            </>
          )}
          {mode === "legal" && (
            <>
              <Alert severity={doc.legal_hold ? "info" : "warning"}>
                {doc.legal_hold
                  ? "Releasing the hold re-enables retention review. Confirm the hold is no longer required."
                  : "While on legal hold, the record cannot proceed to disposal."}
              </Alert>
              <TextField label="Reason" value={values.reason} onChange={set("reason")} multiline minRows={2} fullWidth />
            </>
          )}
          {mode === "end" && (
            <>
              <Alert severity="warning">
                Ending retention closes the record's retention lifecycle. The audit trail remains.
              </Alert>
              <TextField label="Reason" value={values.reason} onChange={set("reason")} multiline minRows={2} fullWidth />
            </>
          )}
          {mode === "disposal" && (
            <>
              <Alert severity="warning">
                Disposal requires an independent approval before destruction can be recorded.
              </Alert>
              <TextField label="Disposal reason" value={values.reason} onChange={set("reason")} multiline minRows={2} fullWidth />
              <TextField
                label="Supporting information"
                value={values.supporting}
                onChange={set("supporting")}
                multiline
                minRows={2}
                fullWidth
              />
            </>
          )}
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={busy}>
          Cancel
        </Button>
        <Button variant="contained" onClick={submit} disabled={disabled}>
          {busy ? <CircularProgress size={20} color="inherit" /> : "Confirm"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

export default function DocumentDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { notify } = useToast();
  const queryClient = useQueryClient();
  const uploadInput = useRef(null);
  const [dialog, setDialog] = useState("");
  const [actionError, setActionError] = useState("");
  const [uploading, setUploading] = useState(false);

  const { data: doc, isLoading, error } = useQuery({
    queryKey: ["document", id],
    queryFn: async () => (await api.get(`${endpoints.documents}${id}/`)).data,
  });

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ["document", id] });
    queryClient.invalidateQueries({ queryKey: ["documents"] });
    queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    queryClient.invalidateQueries({ queryKey: ["retention"] });
  };

  const submitMutation = useMutation({
    mutationFn: () => api.post(`${endpoints.documents}${id}/submit_for_review/`),
    onSuccess: () => {
      notify("Submitted for approval.");
      invalidate();
    },
    onError: (mutationError) => setActionError(getErrorMessage(mutationError)),
  });

  const downloadFile = async (file) => {
    try {
      const { data } = await api.get(`${endpoints.documents}${id}/download/`, { params: { file: file.id } });
      window.open(data.url, "_blank", "noopener,noreferrer");
    } catch (downloadError) {
      notify(getErrorMessage(downloadError), "error");
    }
  };

  const uploadFile = async (event) => {
    const file = event.target.files?.[0];
    if (!file) {
      return;
    }
    setUploading(true);
    setActionError("");
    try {
      const formData = new FormData();
      formData.append("file", file);
      await api.post(`${endpoints.documents}${id}/upload-file/`, formData);
      notify("File uploaded.");
      invalidate();
    } catch (uploadError) {
      setActionError(getErrorMessage(uploadError));
    } finally {
      setUploading(false);
      event.target.value = "";
    }
  };

  if (isLoading) {
    return (
      <Box display="flex" justifyContent="center" py={8}>
        <CircularProgress />
      </Box>
    );
  }

  if (error || !doc) {
    return <Alert severity="error">Could not load this document.</Alert>;
  }

  const permissions = doc.permissions || {};
  const canConfigureRetention = permissions.can_manage_retention;
  const canUpload = (permissions.can_edit || user?.is_superuser) && doc.status !== "closed";

  return (
    <>
      <Button startIcon={<ArrowLeft size={16} />} onClick={() => navigate("/documents")} sx={{ mb: 2 }}>
        Back to register
      </Button>
      <PageHeader
        title={doc.title}
        subtitle={`${doc.reference_number} · ${doc.department?.name} · Registered ${formatDate(doc.created_at)}`}
        actions={
          <>
            <StatusChip value={doc.status} label={doc.status_label} size="medium" />
            {permissions.can_submit && ["draft", "returned"].includes(doc.status) && (
              <Button
                variant="contained"
                startIcon={<Send size={16} />}
                onClick={() => submitMutation.mutate()}
                disabled={submitMutation.isPending}
              >
                Submit for approval
              </Button>
            )}
            {permissions.can_request_disposal && (
              <Button variant="outlined" color="warning" startIcon={<Trash2 size={16} />} onClick={() => setDialog("disposal")}>
                Request disposal
              </Button>
            )}
          </>
        }
      />

      {actionError && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setActionError("")}>
          {actionError}
        </Alert>
      )}

      <Grid container spacing={2.5}>
        <Grid item xs={12} lg={8}>
          <Stack spacing={2.5}>
            <Card>
              <CardContent>
                <Typography variant="subtitle1" mb={2}>
                  Record details
                </Typography>
                <Grid container spacing={2}>
                  <DetailRow label="Type">{doc.main_type_name}</DetailRow>
                  <DetailRow label="Subtype">{doc.subtype_name || "-"}</DetailRow>
                  <DetailRow label="Classification">
                    {doc.classification_name} · {titleCase(doc.sensitivity)}
                  </DetailRow>
                  <DetailRow label="Visibility">{doc.visibility || "-"}</DetailRow>
                  <DetailRow label="Submitter">
                    {doc.submitter?.display_name} ({doc.submitter?.username})
                  </DetailRow>
                  <DetailRow label="Other record type">{doc.other_description || "-"}</DetailRow>
                  <DetailRow label="Record start">{formatDate(doc.record_start_date)}</DetailRow>
                  <DetailRow label="Record end">{formatDate(doc.record_end_date)}</DetailRow>
                  <DetailRow label="Calendar date">{formatDate(doc.calendar_date)}</DetailRow>
                  <DetailRow label="Authorized users">
                    {(doc.authorized_users || []).map((item) => item.display_name).join(", ") || "-"}
                  </DetailRow>
                  <Grid item xs={12}>
                    <Typography variant="caption" color="text.secondary">
                      Description
                    </Typography>
                    <Typography variant="body2" sx={{ whiteSpace: "pre-wrap" }}>
                      {doc.description || "No description provided."}
                    </Typography>
                  </Grid>
                </Grid>
              </CardContent>
            </Card>

            <Card>
              <CardContent>
                <Typography variant="subtitle1" mb={2}>
                  Files
                </Typography>
                {canUpload && (
                  <>
                    <input
                      ref={uploadInput}
                      type="file"
                      hidden
                      onChange={uploadFile}
                      accept=".pdf,.doc,.docx,.xls,.xlsx,.csv,.txt,.png,.jpg,.jpeg,.tif,.tiff,.zip"
                    />
                    <Button
                      variant="outlined"
                      startIcon={<FileUp size={16} />}
                      onClick={() => uploadInput.current?.click()}
                      disabled={uploading}
                      sx={{ mb: 2 }}
                    >
                      {uploading ? "Uploading…" : "Upload file"}
                    </Button>
                  </>
                )}
                {(doc.files || []).length === 0 ? (
                  <Typography variant="body2" color="text.secondary">
                    No files uploaded.
                  </Typography>
                ) : (
                  <Table size="small">
                    <TableHead>
                      <TableRow>
                        <TableCell>Name</TableCell>
                        <TableCell>Version</TableCell>
                        <TableCell>Size</TableCell>
                        <TableCell>Scan</TableCell>
                        <TableCell>Uploaded</TableCell>
                        <TableCell align="right">Download</TableCell>
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {doc.files.map((file) => (
                        <TableRow key={file.id}>
                          <TableCell>{file.original_name}</TableCell>
                          <TableCell>v{file.version}</TableCell>
                          <TableCell>{formatBytes(file.size)}</TableCell>
                          <TableCell>
                            <StatusChip value={file.scan_status} label={titleCase(file.scan_status)} />
                          </TableCell>
                          <TableCell>{formatDateTime(file.created_at)}</TableCell>
                          <TableCell align="right">
                            <Tooltip title="Download">
                              <span>
                                <IconButton
                                  size="small"
                                  disabled={!permissions.can_download}
                                  onClick={() => downloadFile(file)}
                                >
                                  <Download size={16} />
                                </IconButton>
                              </span>
                            </Tooltip>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardContent>
                <Typography variant="subtitle1" mb={2}>
                  Approval history
                </Typography>
                {(doc.approvals || []).length === 0 && (
                  <Typography variant="body2" color="text.secondary">
                    Not submitted for approval yet.
                  </Typography>
                )}
                <Stack spacing={1.5}>
                  {(doc.approvals || []).map((approval) => (
                    <Box key={approval.id} sx={{ borderLeft: 3, borderColor: "divider", pl: 2 }}>
                      <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap">
                        <Typography variant="body2" fontWeight={700}>
                          {approval.order}. {approval.step_name}
                        </Typography>
                        {approval.decision === "pending" ? (
                          <Chip size="small" label="Pending" variant="outlined" />
                        ) : (
                          <StatusChip
                            value={approval.decision === "approved" ? "approved" : approval.decision === "rejected" ? "rejected" : "returned"}
                            label={approval.decision_label}
                          />
                        )}
                      </Stack>
                      <Typography variant="caption" color="text.secondary">
                        {approval.assignee_role_name}
                        {approval.decided_by_name ? ` · ${approval.decided_by_name}` : ""}
                        {approval.decided_at ? ` · ${formatDateTime(approval.decided_at)}` : ""}
                      </Typography>
                      {approval.comment && <Typography variant="body2">{approval.comment}</Typography>}
                    </Box>
                  ))}
                </Stack>
              </CardContent>
            </Card>
          </Stack>
        </Grid>

        <Grid item xs={12} lg={4}>
          <Stack spacing={2.5}>
            <Card>
              <CardContent>
                <Stack direction="row" alignItems="center" spacing={1} mb={1}>
                  <Timer size={18} />
                  <Typography variant="subtitle1">Retention</Typography>
                </Stack>
                <RetentionSuggestion display={doc.suggested_retention_display} />
                <Stack spacing={1.5} mt={2}>
                  <Box>
                    <Typography variant="caption" color="text.secondary">
                      Confirmed retention
                    </Typography>
                    <Typography variant="body1" fontWeight={700}>
                      {doc.actual_retention_years ? `${doc.actual_retention_years} years` : "Not confirmed"}
                    </Typography>
                  </Box>
                  {doc.retention_basis_type && (
                    <Box>
                      <Typography variant="caption" color="text.secondary">
                        Basis
                      </Typography>
                      <Typography variant="body2">{titleCase(doc.retention_basis_type)}</Typography>
                      <Typography variant="caption">{doc.retention_basis_justification}</Typography>
                    </Box>
                  )}
                  <Box>
                    <Typography variant="caption" color="text.secondary">
                      Review date
                    </Typography>
                    <Typography variant="body2">{formatDate(doc.retention_review_date)}</Typography>
                  </Box>
                  <Box>
                    <Typography variant="caption" color="text.secondary">
                      Status
                    </Typography>
                    <Box>
                      <StatusChip value={doc.retention_status} label={doc.retention_status_label || "Not set"} />
                    </Box>
                  </Box>
                  {doc.legal_hold && (
                    <Alert severity="warning" icon={<Gavel size={18} />}>
                      Legal hold: {doc.legal_hold_reason || "held"}
                    </Alert>
                  )}
                  {canConfigureRetention && (
                    <Stack spacing={1}>
                      <Button
                        size="small"
                        variant="outlined"
                        startIcon={<LockKeyhole size={16} />}
                        onClick={() => setDialog("retention")}
                      >
                        {doc.actual_retention_years ? "Change retention" : "Confirm retention"}
                      </Button>
                      {doc.retention_status && doc.status !== "closed" && (
                        <Button
                          size="small"
                          variant="outlined"
                          startIcon={<Timer size={16} />}
                          onClick={() => setDialog("extend")}
                        >
                          Extend retention
                        </Button>
                      )}
                      <Button
                        size="small"
                        variant="outlined"
                        color={doc.legal_hold ? "success" : "warning"}
                        startIcon={doc.legal_hold ? <PlayCircle size={16} /> : <PauseCircle size={16} />}
                        onClick={() => setDialog("legal")}
                      >
                        {doc.legal_hold ? "Release legal hold" : "Place legal hold"}
                      </Button>
                      {doc.status === "approved" && doc.retention_status && (
                        <Button
                          size="small"
                          variant="text"
                          color="error"
                          startIcon={<Trash2 size={16} />}
                          onClick={() => setDialog("end")}
                        >
                          End retention
                        </Button>
                      )}
                    </Stack>
                  )}
                </Stack>
              </CardContent>
            </Card>

            <Card>
              <CardContent>
                <Typography variant="subtitle1" mb={1.5}>
                  Workflow
                </Typography>
                {doc.current_workflow ? (
                  <Stack spacing={1}>
                    <Typography variant="body2">{doc.current_workflow.template}</Typography>
                    <StatusChip value={doc.current_workflow.status === "in_progress" ? "pending_approval" : "approved"} label={titleCase(doc.current_workflow.status)} />
                    <Typography variant="body2" color="text.secondary">
                      Current step: {doc.current_workflow.current_step || "Completed"}
                    </Typography>
                  </Stack>
                ) : (
                  <Typography variant="body2" color="text.secondary">
                    No workflow has been started.
                  </Typography>
                )}
                <Divider sx={{ my: 2 }} />
                <Typography variant="subtitle2" mb={1}>
                  Retention history
                </Typography>
                {(doc.retention_events || []).length === 0 && (
                  <Typography variant="body2" color="text.secondary">
                    No retention changes recorded.
                  </Typography>
                )}
                <Stack spacing={1}>
                  {(doc.retention_events || []).map((event) => (
                    <Box key={event.id}>
                      <Typography variant="body2" fontWeight={600}>
                        {event.event_type_label}
                      </Typography>
                      <Typography variant="caption" color="text.secondary" display="block">
                        {event.actor_name} · {formatDateTime(event.created_at)}
                      </Typography>
                      {event.reason && <Typography variant="caption">{event.reason}</Typography>}
                    </Box>
                  ))}
                </Stack>
              </CardContent>
            </Card>
          </Stack>
        </Grid>
      </Grid>

      <ActionDialog
        mode={dialog}
        document={doc}
        open={Boolean(dialog)}
        onClose={() => setDialog("")}
        onSaved={invalidate}
      />
    </>
  );
}
