import { useMemo, useRef, useState } from "react";
import { Controller, useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useNavigate } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  CircularProgress,
  Divider,
  Grid,
  IconButton,
  List,
  ListItem,
  ListItemText,
  MenuItem,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import { Paperclip, Trash2, Upload } from "lucide-react";
import api, { getErrorMessage } from "../api/client";
import { endpoints } from "../api/endpoints";
import PageHeader from "../components/PageHeader";
import RetentionSuggestion from "../components/RetentionSuggestion";
import { useAuth } from "../features/auth/AuthContext";
import { useToast } from "../app/ToastProvider";
import { can } from "../utils/permissions";

const idField = z.coerce.number({ invalid_type_error: "Required" }).int().positive("Required");

const schema = z.object({
  title: z.string().trim().min(3, "Enter a title with at least 3 characters").max(255),
  description: z.string().optional(),
  other_description: z.string().optional(),
  department: idField,
  main_type: idField,
  subtype: z.union([z.coerce.number().int().positive(), z.literal("")]).optional(),
  classification: idField,
  record_start_date: z.string().optional(),
  record_end_date: z.string().optional(),
  calendar_date: z.string().optional(),
  authorized_users: z.array(z.coerce.number()).optional(),
  authorized_groups: z.string().optional(),
});

export default function RegisterDocumentPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { notify } = useToast();
  const fileInput = useRef(null);
  const [files, setFiles] = useState([]);
  const [formError, setFormError] = useState("");

  const {
    data: options,
    isLoading,
    error: optionsError,
  } = useQuery({
    queryKey: ["register-options"],
    queryFn: async () => {
      const [departments, types, subtypes, classifications, users] = await Promise.all([
        api.get(endpoints.departments, { params: { page_size: 200, active: 1 } }),
        api.get(endpoints.documentTypes, { params: { page_size: 200, active: 1 } }),
        api.get(endpoints.documentSubtypes, { params: { page_size: 500, active: 1 } }),
        api.get(endpoints.classifications, { params: { page_size: 200, active: 1 } }),
        api.get(endpoints.users, { params: { page_size: 300, is_active: 1 } }),
      ]);
      return {
        departments: departments.data.results,
        types: types.data.results,
        subtypes: subtypes.data.results,
        classifications: classifications.data.results,
        users: users.data.results,
      };
    },
  });

  const {
    register,
    control,
    watch,
    setValue,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(schema),
    defaultValues: {
      title: "",
      description: "",
      other_description: "",
      department: user?.department?.id || "",
      main_type: "",
      subtype: "",
      classification: "",
      record_start_date: "",
      record_end_date: "",
      calendar_date: "",
      authorized_users: [],
      authorized_groups: "",
    },
  });

  const mainTypeId = watch("main_type");
  const subtypeId = watch("subtype");
  const classificationId = watch("classification");

  const subtypes = useMemo(
    () => (options?.subtypes || []).filter((item) => Number(item.main_type) === Number(mainTypeId)),
    [options, mainTypeId]
  );
  const selectedType = (options?.types || []).find((item) => item.id === Number(mainTypeId));
  const selectedSubtype = (options?.subtypes || []).find((item) => item.id === Number(subtypeId));
  const selectedClassification = (options?.classifications || []).find(
    (item) => item.id === Number(classificationId)
  );
  const departmentOptions = useMemo(() => {
    const all = options?.departments || [];
    if (can(user, "system.configure")) {
      return all;
    }
    return all.filter((item) => item.id === user?.department?.id);
  }, [options, user]);

  const createDocument = useMutation({
    mutationFn: async ({ payload, selectedFiles }) => {
      const { data: document } = await api.post(endpoints.documents, payload);
      for (const file of selectedFiles) {
        const formData = new FormData();
        formData.append("file", file);
        await api.post(`${endpoints.documents}${document.id}/upload-file/`, formData);
      }
      return document;
    },
  });

  const submitForReview = async (documentId) => {
    await api.post(`${endpoints.documents}${documentId}/submit_for_review/`);
  };

  const onSave = async (values) => {
    setFormError("");
    const payload = {
      title: values.title.trim(),
      description: values.description || "",
      other_description: values.other_description || "",
      department: Number(values.department),
      main_type: Number(values.main_type),
      subtype: values.subtype ? Number(values.subtype) : null,
      classification: Number(values.classification),
      record_start_date: values.record_start_date || null,
      record_end_date: values.record_end_date || null,
      calendar_date: values.calendar_date || null,
      authorized_users: values.authorized_users || [],
      authorized_groups: values.authorized_groups || "",
    };
    let document;
    try {
      document = await createDocument.mutateAsync({ payload, selectedFiles: files });
    } catch (error) {
      setFormError(getErrorMessage(error));
      return;
    }
    notify(`${document.reference_number} saved as a draft.`);
    navigate(`/documents/${document.id}`);
  };

  const onSaveAndSubmit = async (values) => {
    setFormError("");
    let document;
    try {
      const payload = {
        title: values.title.trim(),
        description: values.description || "",
        other_description: values.other_description || "",
        department: Number(values.department),
        main_type: Number(values.main_type),
        subtype: values.subtype ? Number(values.subtype) : null,
        classification: Number(values.classification),
        record_start_date: values.record_start_date || null,
        record_end_date: values.record_end_date || null,
        calendar_date: values.calendar_date || null,
        authorized_users: values.authorized_users || [],
        authorized_groups: values.authorized_groups || "",
      };
      document = await createDocument.mutateAsync({ payload, selectedFiles: files });
      await submitForReview(document.id);
      notify(`${document.reference_number} submitted for approval.`);
    } catch (error) {
      setFormError(getErrorMessage(error));
      if (document) {
        navigate(`/documents/${document.id}`);
      }
      return;
    }
    navigate(`/documents/${document.id}`);
  };

  if (isLoading) {
    return (
      <Box display="flex" justifyContent="center" py={8}>
        <CircularProgress />
      </Box>
    );
  }

  if (optionsError) {
    return <Alert severity="error">Could not load register options.</Alert>;
  }

  return (
    <>
      <PageHeader
        title="Register document"
        subtitle="Capture the record metadata. Retention is suggested from the record type and must be confirmed through approval."
      />

      <form noValidate>
        <Stack spacing={2.5}>
          {formError && <Alert severity="error">{formError}</Alert>}

          <Card>
            <CardContent>
              <Typography variant="subtitle1" mb={2}>
                Record details
              </Typography>
              <Grid container spacing={2}>
                <Grid item xs={12}>
                  <TextField
                    fullWidth
                    label="Title"
                    {...register("title")}
                    error={Boolean(errors.title)}
                    helperText={errors.title?.message}
                  />
                </Grid>
                <Grid item xs={12} md={6}>
                  <Controller
                    name="department"
                    control={control}
                    render={({ field }) => (
                      <TextField
                        select
                        fullWidth
                        label="Department"
                        {...field}
                        error={Boolean(errors.department)}
                        helperText={errors.department?.message}
                      >
                        {departmentOptions.map((item) => (
                          <MenuItem key={item.id} value={item.id}>
                            {item.name}
                          </MenuItem>
                        ))}
                      </TextField>
                    )}
                  />
                </Grid>
                <Grid item xs={12} md={6}>
                  <Controller
                    name="main_type"
                    control={control}
                    render={({ field }) => (
                      <TextField
                        select
                        fullWidth
                        label="Document type"
                        {...field}
                        onChange={(event) => {
                          field.onChange(event);
                          setValue("subtype", "");
                        }}
                        error={Boolean(errors.main_type)}
                        helperText={errors.main_type?.message}
                      >
                        {(options?.types || []).map((item) => (
                          <MenuItem key={item.id} value={item.id}>
                            {item.name}
                          </MenuItem>
                        ))}
                      </TextField>
                    )}
                  />
                </Grid>
                <Grid item xs={12} md={6}>
                  <Controller
                    name="subtype"
                    control={control}
                    render={({ field }) => (
                      <TextField
                        select
                        fullWidth
                        label="Subtype"
                        {...field}
                        disabled={!mainTypeId}
                        error={Boolean(errors.subtype)}
                        helperText={
                          errors.subtype?.message ||
                          (selectedType?.allows_free_text ? "Optional; describe the record type below if none applies." : "")
                        }
                      >
                        <MenuItem value="">None</MenuItem>
                        {subtypes.map((item) => (
                          <MenuItem key={item.id} value={item.id}>
                            {item.name}
                          </MenuItem>
                        ))}
                      </TextField>
                    )}
                  />
                </Grid>
                <Grid item xs={12} md={6}>
                  <Controller
                    name="classification"
                    control={control}
                    render={({ field }) => (
                      <TextField
                        select
                        fullWidth
                        label="Classification"
                        {...field}
                        error={Boolean(errors.classification)}
                        helperText={errors.classification?.message}
                      >
                        {(options?.classifications || []).map((item) => (
                          <MenuItem key={item.id} value={item.id}>
                            {item.name} · {item.sensitivity}
                          </MenuItem>
                        ))}
                      </TextField>
                    )}
                  />
                </Grid>
                {selectedType?.allows_free_text && !selectedSubtype && (
                  <Grid item xs={12}>
                    <TextField
                      fullWidth
                      label="Other record type description"
                      {...register("other_description")}
                      error={Boolean(errors.other_description)}
                      helperText="Required when a free-text record type has no configured subtype."
                    />
                  </Grid>
                )}
                <Grid item xs={12}>
                  <TextField
                    fullWidth
                    multiline
                    minRows={2}
                    label="Description"
                    {...register("description")}
                  />
                </Grid>
                <Grid item xs={12} md={4}>
                  <TextField
                    fullWidth
                    type="date"
                    label="Record start date"
                    InputLabelProps={{ shrink: true }}
                    {...register("record_start_date")}
                  />
                </Grid>
                <Grid item xs={12} md={4}>
                  <TextField
                    fullWidth
                    type="date"
                    label="Record end date"
                    InputLabelProps={{ shrink: true }}
                    {...register("record_end_date")}
                  />
                </Grid>
                <Grid item xs={12} md={4}>
                  <TextField
                    fullWidth
                    type="date"
                    label="Calendar date"
                    InputLabelProps={{ shrink: true }}
                    {...register("calendar_date")}
                  />
                </Grid>
              </Grid>
            </CardContent>
          </Card>

          <Card>
            <CardContent>
              <Typography variant="subtitle1" mb={2}>
                Access control
              </Typography>
              <Grid container spacing={2}>
                <Grid item xs={12} md={6}>
                  <Controller
                    name="authorized_users"
                    control={control}
                    render={({ field }) => (
                      <TextField
                        select
                        fullWidth
                        label="Authorized users"
                        {...field}
                        SelectProps={{ multiple: true }}
                        helperText={
                          selectedClassification?.requires_authorized_users
                            ? "This classification requires at least one authorized user."
                            : "Optional additional users who may access this record."
                        }
                      >
                        {(options?.users || []).map((item) => (
                          <MenuItem key={item.id} value={item.id}>
                            {item.display_name || item.username}
                          </MenuItem>
                        ))}
                      </TextField>
                    )}
                  />
                </Grid>
                <Grid item xs={12} md={6}>
                  <TextField
                    fullWidth
                    label="Authorized AD groups"
                    helperText="Optional group names, separated by commas."
                    {...register("authorized_groups")}
                  />
                </Grid>
              </Grid>
            </CardContent>
          </Card>

          <Card>
            <CardContent>
              <Stack direction="row" alignItems="center" spacing={1} mb={1}>
                <Paperclip size={18} />
                <Typography variant="subtitle1">Files</Typography>
              </Stack>
              <Typography variant="body2" color="text.secondary" mb={2}>
                Optional at registration. Files are checksummed and scanned on upload.
              </Typography>
              <input
                ref={fileInput}
                type="file"
                multiple
                hidden
                onChange={(event) => {
                  setFiles((current) => [...current, ...Array.from(event.target.files || [])]);
                  event.target.value = "";
                }}
              />
              <Button variant="outlined" startIcon={<Upload size={16} />} onClick={() => fileInput.current?.click()}>
                Add files
              </Button>
              {files.length > 0 && (
                <List dense>
                  {files.map((file, index) => (
                    <ListItem
                      key={`${file.name}-${index}`}
                      secondaryAction={
                        <IconButton
                          edge="end"
                          onClick={() => setFiles((current) => current.filter((_, itemIndex) => itemIndex !== index))}
                        >
                          <Trash2 size={16} />
                        </IconButton>
                      }
                    >
                      <ListItemText primary={file.name} secondary={file.type || "Unknown type"} />
                    </ListItem>
                  ))}
                </List>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardContent>
              <RetentionSuggestion display={selectedSubtype?.suggested_retention_display || selectedSubtype?.suggested_retention_note} />
            </CardContent>
          </Card>

          <Box display="flex" justifyContent="flex-end" gap={1.5}>
            <Button variant="text" onClick={() => navigate("/documents")}>
              Cancel
            </Button>
            <Button variant="outlined" onClick={handleSubmit(onSave)} disabled={isSubmitting || createDocument.isPending}>
              Save draft
            </Button>
            {can(user, "document.submit") && (
              <Button
                variant="contained"
                onClick={handleSubmit(onSaveAndSubmit)}
                disabled={isSubmitting || createDocument.isPending}
              >
                Save and submit for approval
              </Button>
            )}
          </Box>
        </Stack>
      </form>
    </>
  );
}
