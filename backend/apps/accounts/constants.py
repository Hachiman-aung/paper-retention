ALL_PERMISSION_KEYS = [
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
]

EMPLOYEE_PERMISSIONS = [
    "document.create",
    "document.view",
    "document.edit",
    "document.submit",
    "document.download",
]

DEPARTMENT_HEAD_PERMISSIONS = EMPLOYEE_PERMISSIONS + [
    "document.approve",
    "document.reject",
    "retention.configure",
    "retention.extend",
    "disposal.request",
]

AUDIT_PERMISSIONS = [
    "document.view",
    "document.download",
    "document.approve",
    "document.reject",
    "audit.view",
    "retention.configure",
    "retention.extend",
    "disposal.request",
]

FINANCE_PERMISSIONS = [
    "document.view",
    "document.download",
    "document.approve",
    "document.reject",
]

DISPOSAL_AUTHORITY_PERMISSIONS = [
    "document.view",
    "document.download",
    "disposal.approve",
    "destruction.record",
    "retention.configure",
    "retention.extend",
]

SYSTEM_ADMIN_PERMISSIONS = list(ALL_PERMISSION_KEYS)

ROLE_SEED = [
    {
        "name": "Employee",
        "code": "employee",
        "description": "Registers and manages their own documents.",
        "permissions": EMPLOYEE_PERMISSIONS,
    },
    {
        "name": "Department Head",
        "code": "department-head",
        "description": "First-stage reviewer for the department.",
        "permissions": DEPARTMENT_HEAD_PERMISSIONS,
    },
    {
        "name": "Audit & Compliance",
        "code": "audit-compliance",
        "description": "Compliance review and audit access.",
        "permissions": AUDIT_PERMISSIONS,
    },
    {
        "name": "Finance-SPA",
        "code": "finance-spa",
        "description": "Finance-SPA review stage.",
        "permissions": FINANCE_PERMISSIONS,
    },
    {
        "name": "Disposal Authority",
        "code": "disposal-authority",
        "description": "Reviews disposal requests and authorises destruction.",
        "permissions": DISPOSAL_AUTHORITY_PERMISSIONS,
    },
    {
        "name": "System Administrator",
        "code": "system-administrator",
        "description": "Configures master data, mappings and notifications.",
        "permissions": SYSTEM_ADMIN_PERMISSIONS,
    },
    {
        "name": "Super Admin",
        "code": "super-admin",
        "description": "Full system access.",
        "permissions": SYSTEM_ADMIN_PERMISSIONS,
    },
]
