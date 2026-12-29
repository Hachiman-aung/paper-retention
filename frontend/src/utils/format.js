import dayjs from "dayjs";

export function formatDate(value) {
  return value ? dayjs(value).format("DD MMM YYYY") : "-";
}

export function formatDateTime(value) {
  return value ? dayjs(value).format("DD MMM YYYY HH:mm") : "-";
}

export function formatBytes(bytes) {
  if (!bytes && bytes !== 0) {
    return "-";
  }
  if (bytes < 1024) {
    return `${bytes} B`;
  }
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function titleCase(value) {
  if (!value) {
    return "";
  }
  return String(value)
    .replaceAll("_", " ")
    .replace(/\b\w/g, (character) => character.toUpperCase());
}
