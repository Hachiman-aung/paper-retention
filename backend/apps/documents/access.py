from django.db.models import Q

from apps.documents.models import Document


def has_full_scope(user):
    return (
        user.is_superuser
        or user.has_permission_key("system.configure")
        or user.has_permission_key("audit.view")
    )


def restricted_classification_q():
    return Q(classification__sensitivity="critical") | Q(
        classification__requires_authorized_users=True
    )


def visible_documents(user):
    queryset = Document.objects.filter(is_deleted=False).select_related(
        "submitter", "department", "main_type", "subtype", "classification"
    )
    if has_full_scope(user):
        return queryset
    own = Q(submitter=user) | Q(authorized_users=user)
    if user.department_id:
        own |= Q(department_id=user.department_id)
    pending = Q()
    if user.role_id:
        pending = Q(approvals__assignee_role_id=user.role_id, approvals__decision="pending")
    disposal = Q()
    if user.has_permission_key("disposal.approve"):
        disposal = Q(
            status__in=[Document.Status.DISPOSAL_REQUESTED, Document.Status.DISPOSAL_APPROVED]
        ) | Q(retention_status=Document.RetentionStatus.ELIGIBLE)
    standard = ~restricted_classification_q()
    restricted = restricted_classification_q()
    return queryset.filter(
        (standard & own) | (restricted & Q(submitter=user)) | (restricted & Q(authorized_users=user)) | pending | disposal | Q(submitter=user)
    ).distinct()


def can_view(user, document):
    if has_full_scope(user):
        return True
    if document.is_deleted:
        return False
    if document.submitter_id == user.id:
        return True
    if user.is_authenticated and document.authorized_users.filter(pk=user.pk).exists():
        return True
    if user.role_id and document.approvals.filter(
        decision="pending", assignee_role_id=user.role_id
    ).exists():
        return True
    if user.has_permission_key("disposal.approve") and (
        document.status
        in [Document.Status.DISPOSAL_REQUESTED, Document.Status.DISPOSAL_APPROVED]
        or document.retention_status == Document.RetentionStatus.ELIGIBLE
    ):
        return True
    restricted = (
        document.classification.sensitivity == "critical"
        or document.classification.requires_authorized_users
    )
    if restricted:
        return False
    return document.department_id == user.department_id and user.department_id is not None


def can_edit(user, document):
    if document.status not in [Document.Status.DRAFT, Document.Status.RETURNED]:
        return False
    return user.is_superuser or document.submitter_id == user.id


def can_download(user, document):
    return user.has_permission_key("document.download") and can_view(user, document)


def can_manage_retention(user, document):
    if not user.has_permission_key("retention.configure"):
        return False
    if user.is_superuser or user.has_permission_key("audit.view") or user.has_permission_key(
        "system.configure"
    ):
        return True
    if user.has_permission_key("disposal.approve"):
        return True
    return user.department_id == document.department_id and user.department_id is not None
