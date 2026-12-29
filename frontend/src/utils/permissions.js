export function can(user, permission) {
  if (!user) {
    return false;
  }
  if (user.is_superuser) {
    return true;
  }
  return Array.isArray(user.permissions) && user.permissions.includes(permission);
}

export function hasAny(user, permissions) {
  return permissions.some((permission) => can(user, permission));
}
