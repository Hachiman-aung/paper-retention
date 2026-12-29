import { useEffect, useMemo, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Checkbox,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControlLabel,
  Grid,
  MenuItem,
  Stack,
  Switch,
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
import { Plus } from "lucide-react";
import api, { getErrorMessage } from "../api/client";
import { endpoints } from "../api/endpoints";
import PageHeader from "../components/PageHeader";
import StatusChip from "../components/StatusChip";
import { useToast } from "../app/ToastProvider";
import { formatDateTime, titleCase } from "../utils/format";

const PERMISSION_OPTIONS = [
  "document.create",
  "document.view",
  "document.edit",
  "document.submit",
  "document.approve",
  "document.reject",
  "document.download",
  "retention.configure",
  "retention.extend",
  "disposal.request",
  "disposal.approve",
  "destruction.record",
  "audit.view",
  "system.configure",
];

const SENSITIVITY_OPTIONS = ["critical", "high", "medium", "low"];

function EntityDialog({ open, title, fields, initial, onClose, onSave }) {
  const [values, setValues] = useState({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (open) {
      setValues(initial || {});
      setError("");
    }
  }, [open, initial]);

  const set = (name) => (event) => {
    const target = event.target;
    const value = target.type === "checkbox" ? target.checked : target.value;
    setValues((current) => ({ ...current, [name]: value }));
  };

  const missing = fields.some((field) => {
    if (!field.required) {
      return false;
    }
    const value = values[field.name];
    return value === undefined || value === null || value === "" || (Array.isArray(value) && value.length === 0);
  });

  const submit = async () => {
    setBusy(true);
    setError("");
    try {
      await onSave(values);
      onClose();
    } catch (saveError) {
      setError(getErrorMessage(saveError));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Dialog open={open} onClose={busy ? undefined : onClose} maxWidth="sm" fullWidth>
      <DialogTitle>{title}</DialogTitle>
      <DialogContent>
        <Stack spacing={2} mt={1}>
          {error && <Alert severity="error">{error}</Alert>}
          {fields.map((field) => {
            const value = values[field.name] ?? (field.type === "switch" ? false : field.type === "multiselect" ? [] : "");
            if (field.type === "switch") {
              return (
                <FormControlLabel
                  key={field.name}
                  control={<Switch checked={Boolean(value)} onChange={set(field.name)} />}
                  label={field.label}
                />
              );
            }
            if (field.type === "select" || field.type === "multiselect") {
              const multiple = field.type === "multiselect";
              return (
                <TextField
                  key={field.name}
                  select
                  fullWidth
                  label={field.label}
                  value={multiple ? value || [] : value}
                  onChange={set(field.name)}
                  SelectProps={{
                    multiple,
                    renderValue: multiple
                      ? (selected) => `${selected.length} selected`
                      : undefined,
                  }}
                  helperText={field.helperText}
                >
                  {!multiple && field.allowEmpty && <MenuItem value="">None</MenuItem>}
                  {(field.options || []).map((option) => (
                    <MenuItem key={option.value} value={option.value}>
                      {multiple && <Checkbox size="small" checked={(value || []).includes(option.value)} />}
                      {option.label}
                    </MenuItem>
                  ))}
                </TextField>
              );
            }
            return (
              <TextField
                key={field.name}
                fullWidth
                label={field.label}
                type={field.type === "number" ? "number" : "text"}
                multiline={field.type === "textarea"}
                minRows={field.type === "textarea" ? 2 : undefined}
                value={value}
                onChange={set(field.name)}
                helperText={field.helperText}
              />
            );
          })}
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={busy}>
          Cancel
        </Button>
        <Button variant="contained" onClick={submit} disabled={busy || missing}>
          Save
        </Button>
      </DialogActions>
    </Dialog>
  );
}

function SectionHeader({ title, onAdd }) {
  return (
    <Stack direction="row" alignItems="center" justifyContent="space-between" mb={2}>
      <Typography variant="subtitle1">{title}</Typography>
      {onAdd && (
        <Button size="small" variant="outlined" startIcon={<Plus size={16} />} onClick={onAdd}>
          Add
        </Button>
      )}
    </Stack>
  );
}

export default function AdminPage() {
  const queryClient = useQueryClient();
  const { notify } = useToast();
  const [tab, setTab] = useState(0);
  const [dialog, setDialog] = useState(null);
  const [notificationForm, setNotificationForm] = useState(null);
  const [savingSettings, setSavingSettings] = useState(false);

  const admin = useQuery({
    queryKey: ["admin"],
    queryFn: async () => {
      const [users, roles, departments, types, subtypes, classifications, settings, mappings, templates, steps] =
        await Promise.all([
          api.get(endpoints.users, { params: { page_size: 300 } }),
          api.get(endpoints.roles, { params: { page_size: 200 } }),
          api.get(endpoints.departments, { params: { page_size: 200 } }),
          api.get(endpoints.documentTypes, { params: { page_size: 200 } }),
          api.get(endpoints.documentSubtypes, { params: { page_size: 500 } }),
          api.get(endpoints.classifications, { params: { page_size: 200 } }),
          api.get(endpoints.notificationSettings),
          api.get(endpoints.adGroupMappings, { params: { page_size: 200 } }),
          api.get(endpoints.workflowTemplates, { params: { page_size: 100 } }),
          api.get(endpoints.workflowSteps, { params: { page_size: 500 } }),
        ]);
      return {
        users: users.data.results,
        roles: roles.data.results,
        departments: departments.data.results,
        types: types.data.results,
        subtypes: subtypes.data.results,
        classifications: classifications.data.results,
        settings: settings.data,
        mappings: mappings.data.results,
        templates: templates.data.results,
        steps: steps.data.results,
      };
    },
  });

  useEffect(() => {
    if (admin.data?.settings) {
      setNotificationForm(admin.data.settings);
    }
  }, [admin.data]);

  const departmentOptions = useMemo(
    () => (admin.data?.departments || []).map((item) => ({ value: item.id, label: item.name })),
    [admin.data]
  );
  const roleOptions = useMemo(
    () => (admin.data?.roles || []).map((item) => ({ value: item.id, label: item.name })),
    [admin.data]
  );
  const typeOptions = useMemo(
    () => (admin.data?.types || []).map((item) => ({ value: item.id, label: item.name })),
    [admin.data]
  );

  const invalidate = () => queryClient.invalidateQueries({ queryKey: ["admin"] });

  const saveEntity = async (values) => {
    const kind = dialog.kind;
    try {
      if (kind === "user") {
        await api.patch(`${endpoints.users}${values.id}/`, {
          role: values.role || null,
          department: values.department || null,
          is_active: Boolean(values.is_active),
        });
      } else if (kind === "role") {
        const payload = {
          name: values.name,
          code: values.code,
          description: values.description || "",
          permissions: values.permissions || [],
          active: Boolean(values.active),
        };
        if (values.id) {
          await api.patch(`${endpoints.roles}${values.id}/`, payload);
        } else {
          await api.post(endpoints.roles, payload);
        }
      } else if (kind === "type") {
        const payload = {
          name: values.name,
          code: values.code,
          description: values.description || "",
          allows_free_text: Boolean(values.allows_free_text),
          active: Boolean(values.active),
        };
        if (values.id) {
          await api.patch(`${endpoints.documentTypes}${values.id}/`, payload);
        } else {
          await api.post(endpoints.documentTypes, payload);
        }
      } else if (kind === "subtype") {
        const payload = {
          main_type: Number(values.main_type),
          name: values.name,
          code: values.code,
          description: values.description || "",
          suggested_retention_base: values.suggested_retention_base || "",
          suggested_retention_years:
            values.suggested_retention_years === "" || values.suggested_retention_years === undefined
              ? null
              : Number(values.suggested_retention_years),
          suggested_retention_note: values.suggested_retention_note || "",
          active: Boolean(values.active),
        };
        if (values.id) {
          await api.patch(`${endpoints.documentSubtypes}${values.id}/`, payload);
        } else {
          await api.post(endpoints.documentSubtypes, payload);
        }
      } else if (kind === "classification") {
        const payload = {
          name: values.name,
          code: values.code,
          sensitivity: values.sensitivity,
          visibility: values.visibility || "",
          requires_authorized_users: Boolean(values.requires_authorized_users),
          active: Boolean(values.active),
        };
        if (values.id) {
          await api.patch(`${endpoints.classifications}${values.id}/`, payload);
        } else {
          await api.post(endpoints.classifications, payload);
        }
      } else if (kind === "mapping") {
        const payload = {
          group_name: values.group_name,
          role: values.role || null,
          department: values.department || null,
          active: Boolean(values.active),
        };
        if (values.id) {
          await api.patch(`${endpoints.adGroupMappings}${values.id}/`, payload);
        } else {
          await api.post(endpoints.adGroupMappings, payload);
        }
      }
      notify("Saved.");
      invalidate();
    } catch (error) {
      notify(getErrorMessage(error), "error");
      throw error;
    }
  };

  const saveNotifications = async () => {
    setSavingSettings(true);
    try {
      await api.patch(endpoints.notificationSettings, notificationForm);
      notify("Notification settings saved.");
      invalidate();
    } catch (error) {
      notify(getErrorMessage(error), "error");
    } finally {
      setSavingSettings(false);
    }
  };

  if (admin.isLoading || !notificationForm) {
    return (
      <Box display="flex" justifyContent="center" py={8}>
        <CircularProgress />
      </Box>
    );
  }

  if (admin.error) {
    return <Alert severity="error">Could not load administration data.</Alert>;
  }

  const { users, roles, types, subtypes, classifications, mappings, templates, steps } = admin.data;

  const fieldsByKind = {
    user: [
      { name: "role", label: "Role", type: "select", options: roleOptions, allowEmpty: true },
      { name: "department", label: "Department", type: "select", options: departmentOptions, allowEmpty: true },
      { name: "is_active", label: "Active", type: "switch" },
    ],
    role: [
      { name: "name", label: "Role name", required: true },
      { name: "code", label: "Code", required: true },
      { name: "description", label: "Description", type: "textarea" },
      { name: "permissions", label: "Permissions", type: "multiselect", required: true, options: PERMISSION_OPTIONS.map((item) => ({ value: item, label: item })) },
      { name: "active", label: "Active", type: "switch" },
    ],
    type: [
      { name: "name", label: "Type name", required: true },
      { name: "code", label: "Code", required: true },
      { name: "description", label: "Description", type: "textarea" },
      { name: "allows_free_text", label: "Allow free-text description when no subtype applies", type: "switch" },
      { name: "active", label: "Active", type: "switch" },
    ],
    subtype: [
      { name: "main_type", label: "Document type", type: "select", required: true, options: typeOptions },
      { name: "name", label: "Subtype name", required: true },
      { name: "code", label: "Code", required: true },
      { name: "suggested_retention_base", label: "Suggested retention basis", helperText: "Example: contract period." },
      { name: "suggested_retention_years", label: "Suggested retention years", type: "number" },
      { name: "suggested_retention_note", label: "Suggested retention note", type: "textarea" },
      { name: "description", label: "Description", type: "textarea" },
      { name: "active", label: "Active", type: "switch" },
    ],
    classification: [
      { name: "name", label: "Classification name", required: true },
      { name: "code", label: "Code", required: true },
      {
        name: "sensitivity",
        label: "Sensitivity",
        type: "select",
        required: true,
        options: SENSITIVITY_OPTIONS.map((item) => ({ value: item, label: titleCase(item) })),
      },
      { name: "visibility", label: "Visibility note" },
      { name: "requires_authorized_users", label: "Require named authorized users", type: "switch" },
      { name: "active", label: "Active", type: "switch" },
    ],
    mapping: [
      { name: "group_name", label: "AD group name", required: true },
      { name: "role", label: "Role", type: "select", options: roleOptions, allowEmpty: true },
      { name: "department", label: "Department", type: "select", options: departmentOptions, allowEmpty: true },
      { name: "active", label: "Active", type: "switch" },
    ],
  };

  const dialogInitial = () => {
    if (!dialog) {
      return {};
    }
    if (dialog.kind === "user") {
      return { ...dialog.entity, role: dialog.entity.role || "", department: dialog.entity.department || "" };
    }
    if (dialog.kind === "role") {
      return dialog.entity || { name: "", code: "", description: "", permissions: [], active: true };
    }
    if (dialog.kind === "type") {
      return dialog.entity || { name: "", code: "", description: "", allows_free_text: false, active: true };
    }
    if (dialog.kind === "subtype") {
      return (
        dialog.entity || {
          main_type: "",
          name: "",
          code: "",
          description: "",
          suggested_retention_base: "",
          suggested_retention_years: "",
          suggested_retention_note: "",
          active: true,
        }
      );
    }
    if (dialog.kind === "classification") {
      return (
        dialog.entity || {
          name: "",
          code: "",
          sensitivity: "medium",
          visibility: "",
          requires_authorized_users: false,
          active: true,
        }
      );
    }
    return dialog.entity || { group_name: "", role: "", department: "", active: true };
  };

  return (
    <>
      <PageHeader
        title="Administration"
        subtitle="Manage users, roles, record metadata, approval workflow references and notification settings."
      />
      <Card>
        <Tabs
          value={tab}
          onChange={(_, value) => setTab(value)}
          variant="scrollable"
          allowScrollButtonsMobile
          sx={{ px: 2, borderBottom: 1, borderColor: "divider" }}
        >
          <Tab label="Users" />
          <Tab label="Roles" />
          <Tab label="Record types" />
          <Tab label="Classifications" />
          <Tab label="Workflow" />
          <Tab label="Notifications" />
          <Tab label="AD group mappings" />
        </Tabs>
        <CardContent>
          {tab === 0 && (
            <>
              <SectionHeader title="Users" />
              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Username</TableCell>
                    <TableCell>Name</TableCell>
                    <TableCell>Role</TableCell>
                    <TableCell>Department</TableCell>
                    <TableCell>Active</TableCell>
                    <TableCell>Last login</TableCell>
                    <TableCell align="right">Edit</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {users.map((user) => (
                    <TableRow key={user.id} hover>
                      <TableCell sx={{ fontWeight: 600 }}>{user.username}</TableCell>
                      <TableCell>{user.display_name}</TableCell>
                      <TableCell>{user.role_name || "-"}</TableCell>
                      <TableCell>{user.department_name || "-"}</TableCell>
                      <TableCell>
                        <StatusChip value={user.is_active ? "active" : "closed"} label={user.is_active ? "Active" : "Inactive"} />
                      </TableCell>
                      <TableCell>{user.last_login ? formatDateTime(user.last_login) : "Never"}</TableCell>
                      <TableCell align="right">
                        <Button size="small" onClick={() => setDialog({ kind: "user", entity: user })}>
                          Edit
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </>
          )}

          {tab === 1 && (
            <>
              <SectionHeader title="Roles" onAdd={() => setDialog({ kind: "role", entity: null })} />
              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Name</TableCell>
                    <TableCell>Code</TableCell>
                    <TableCell>Permissions</TableCell>
                    <TableCell>Active</TableCell>
                    <TableCell align="right">Edit</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {roles.map((role) => (
                    <TableRow key={role.id} hover>
                      <TableCell sx={{ fontWeight: 600 }}>{role.name}</TableCell>
                      <TableCell>{role.code}</TableCell>
                      <TableCell>{(role.permissions || []).length} assigned</TableCell>
                      <TableCell>
                        <StatusChip value={role.active ? "active" : "closed"} label={role.active ? "Active" : "Inactive"} />
                      </TableCell>
                      <TableCell align="right">
                        <Button size="small" onClick={() => setDialog({ kind: "role", entity: role })}>
                          Edit
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </>
          )}

          {tab === 2 && (
            <Grid container spacing={3}>
              <Grid item xs={12} lg={5}>
                <SectionHeader title="Document types" onAdd={() => setDialog({ kind: "type", entity: null })} />
                <Table size="small">
                  <TableHead>
                    <TableRow>
                      <TableCell>Name</TableCell>
                      <TableCell>Free text</TableCell>
                      <TableCell>Active</TableCell>
                      <TableCell align="right">Edit</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {types.map((type) => (
                      <TableRow key={type.id} hover>
                        <TableCell>
                          <Typography variant="body2" fontWeight={600}>
                            {type.name}
                          </Typography>
                          <Typography variant="caption" color="text.secondary">
                            {type.code}
                          </Typography>
                        </TableCell>
                        <TableCell>{type.allows_free_text ? "Yes" : "No"}</TableCell>
                        <TableCell>
                          <StatusChip value={type.active ? "active" : "closed"} label={type.active ? "Active" : "Inactive"} />
                        </TableCell>
                        <TableCell align="right">
                          <Button size="small" onClick={() => setDialog({ kind: "type", entity: type })}>
                            Edit
                          </Button>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </Grid>
              <Grid item xs={12} lg={7}>
                <SectionHeader title="Subtypes and retention suggestions" onAdd={() => setDialog({ kind: "subtype", entity: null })} />
                <Table size="small">
                  <TableHead>
                    <TableRow>
                      <TableCell>Subtype</TableCell>
                      <TableCell>Type</TableCell>
                      <TableCell>Suggested retention</TableCell>
                      <TableCell align="right">Edit</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {subtypes.map((subtype) => (
                      <TableRow key={subtype.id} hover>
                        <TableCell>{subtype.name}</TableCell>
                        <TableCell>{subtype.main_type_name}</TableCell>
                        <TableCell>
                          {subtype.suggested_retention_display || (
                            <Typography variant="caption" color="text.secondary">
                              Not specified
                            </Typography>
                          )}
                        </TableCell>
                        <TableCell align="right">
                          <Button size="small" onClick={() => setDialog({ kind: "subtype", entity: subtype })}>
                            Edit
                          </Button>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </Grid>
            </Grid>
          )}

          {tab === 3 && (
            <>
              <SectionHeader title="Classifications" onAdd={() => setDialog({ kind: "classification", entity: null })} />
              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Name</TableCell>
                    <TableCell>Sensitivity</TableCell>
                    <TableCell>Visibility</TableCell>
                    <TableCell>Authorized users</TableCell>
                    <TableCell>Active</TableCell>
                    <TableCell align="right">Edit</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {classifications.map((item) => (
                    <TableRow key={item.id} hover>
                      <TableCell sx={{ fontWeight: 600 }}>{item.name}</TableCell>
                      <TableCell>
                        <StatusChip value={item.sensitivity} label={titleCase(item.sensitivity)} />
                      </TableCell>
                      <TableCell>{item.visibility || "-"}</TableCell>
                      <TableCell>{item.requires_authorized_users ? "Required" : "Optional"}</TableCell>
                      <TableCell>
                        <StatusChip value={item.active ? "active" : "closed"} label={item.active ? "Active" : "Inactive"} />
                      </TableCell>
                      <TableCell align="right">
                        <Button size="small" onClick={() => setDialog({ kind: "classification", entity: item })}>
                          Edit
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </>
          )}

          {tab === 4 && (
            <>
              <SectionHeader title="Workflow templates" />
              <Alert severity="info" sx={{ mb: 2 }}>
                Steps are seeded from the approved standard workflow. Contact the records office before changing
                approval routing; changes apply to new submissions only.
              </Alert>
              {templates.map((template) => (
                <Box key={template.id} mb={3}>
                  <Typography variant="subtitle2">
                    {template.name} {template.is_default ? "(default)" : ""}
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    {template.description || "No description"}
                  </Typography>
                  <Table size="small" sx={{ mt: 1 }}>
                    <TableHead>
                      <TableRow>
                        <TableCell>Order</TableCell>
                        <TableCell>Step</TableCell>
                        <TableCell>Assignee role</TableCell>
                        <TableCell>Department scoped</TableCell>
                        <TableCell>Active</TableCell>
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {steps
                        .filter((step) => step.template === template.id)
                        .map((step) => (
                          <TableRow key={step.id}>
                            <TableCell>{step.order}</TableCell>
                            <TableCell>{step.name}</TableCell>
                            <TableCell>{step.role_name}</TableCell>
                            <TableCell>{step.scope_to_department ? "Yes" : "No"}</TableCell>
                            <TableCell>{step.active ? "Yes" : "No"}</TableCell>
                          </TableRow>
                        ))}
                    </TableBody>
                  </Table>
                </Box>
              ))}
            </>
          )}

          {tab === 5 && (
            <>
              <SectionHeader title="Notification settings" />
              <Grid container spacing={2} sx={{ maxWidth: 760 }}>
                <Grid item xs={12} sm={6}>
                  <FormControlLabel
                    control={
                      <Switch
                        checked={Boolean(notificationForm.email_enabled)}
                        onChange={(event) =>
                          setNotificationForm((current) => ({ ...current, email_enabled: event.target.checked }))
                        }
                      />
                    }
                    label="Email notifications"
                  />
                </Grid>
                <Grid item xs={12} sm={6}>
                  <FormControlLabel
                    control={
                      <Switch
                        checked={Boolean(notificationForm.in_app_enabled)}
                        onChange={(event) =>
                          setNotificationForm((current) => ({ ...current, in_app_enabled: event.target.checked }))
                        }
                      />
                    }
                    label="In-app notifications"
                  />
                </Grid>
                <Grid item xs={12} sm={6}>
                  <TextField
                    fullWidth
                    type="number"
                    label="Reminder days before review"
                    value={notificationForm.reminder_days_before}
                    onChange={(event) =>
                      setNotificationForm((current) => ({ ...current, reminder_days_before: event.target.value }))
                    }
                  />
                </Grid>
                <Grid item xs={12} sm={6}>
                  <TextField
                    fullWidth
                    type="number"
                    label="Approval overdue days"
                    value={notificationForm.overdue_days}
                    onChange={(event) =>
                      setNotificationForm((current) => ({ ...current, overdue_days: event.target.value }))
                    }
                  />
                </Grid>
                <Grid item xs={12} sm={6}>
                  <TextField
                    fullWidth
                    label="Sender email"
                    value={notificationForm.sender_email}
                    onChange={(event) =>
                      setNotificationForm((current) => ({ ...current, sender_email: event.target.value }))
                    }
                  />
                </Grid>
                <Grid item xs={12} sm={6}>
                  <FormControlLabel
                    control={
                      <Switch
                        checked={Boolean(notificationForm.digest_mode)}
                        onChange={(event) =>
                          setNotificationForm((current) => ({ ...current, digest_mode: event.target.checked }))
                        }
                      />
                    }
                    label="Digest mode"
                  />
                </Grid>
                <Grid item xs={12}>
                  <Alert severity="info">
                    Email delivery requires Microsoft Graph credentials to be configured on the server. Without them,
                    notifications remain in-app and email is marked skipped.
                  </Alert>
                </Grid>
                <Grid item xs={12}>
                  <Button variant="contained" onClick={saveNotifications} disabled={savingSettings}>
                    Save notification settings
                  </Button>
                </Grid>
              </Grid>
            </>
          )}

          {tab === 6 && (
            <>
              <SectionHeader title="AD group mappings" onAdd={() => setDialog({ kind: "mapping", entity: null })} />
              <Alert severity="info" sx={{ mb: 2 }}>
                Access is ultimately controlled by role and department assignments. AD mappings are a reference
                for directory integration and do not grant access on their own.
              </Alert>
              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>AD group</TableCell>
                    <TableCell>Role</TableCell>
                    <TableCell>Department</TableCell>
                    <TableCell>Active</TableCell>
                    <TableCell align="right">Edit</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {mappings.map((mapping) => (
                    <TableRow key={mapping.id} hover>
                      <TableCell sx={{ fontWeight: 600 }}>{mapping.group_name}</TableCell>
                      <TableCell>{mapping.role_name || "-"}</TableCell>
                      <TableCell>{mapping.department_name || "-"}</TableCell>
                      <TableCell>
                        <StatusChip value={mapping.active ? "active" : "closed"} label={mapping.active ? "Active" : "Inactive"} />
                      </TableCell>
                      <TableCell align="right">
                        <Button size="small" onClick={() => setDialog({ kind: "mapping", entity: mapping })}>
                          Edit
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </>
          )}
        </CardContent>
      </Card>

      {dialog && (
        <EntityDialog
          open={Boolean(dialog)}
          title={
            dialog.entity
              ? `Edit ${dialog.kind === "type" ? "document type" : dialog.kind}`
              : `Add ${dialog.kind === "type" ? "document type" : dialog.kind}`
          }
          fields={fieldsByKind[dialog.kind]}
          initial={dialogInitial()}
          onClose={() => setDialog(null)}
          onSave={saveEntity}
        />
      )}
    </>
  );
}
