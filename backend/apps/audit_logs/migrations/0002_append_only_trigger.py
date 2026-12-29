from django.db import migrations


FUNCTION_SQL = """
CREATE OR REPLACE FUNCTION docuflow_audit_append_only()
RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'Audit entries are append-only';
END;
$$ LANGUAGE plpgsql;
"""

TRIGGER_SQL = """
DROP TRIGGER IF EXISTS audit_logs_append_only ON audit_logs_auditlog;
CREATE TRIGGER audit_logs_append_only
BEFORE UPDATE OR DELETE ON audit_logs_auditlog
FOR EACH ROW EXECUTE FUNCTION docuflow_audit_append_only();
"""


def add_trigger(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(FUNCTION_SQL)
        cursor.execute(TRIGGER_SQL)


def remove_trigger(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    with schema_editor.connection.cursor() as cursor:
        cursor.execute("DROP TRIGGER IF EXISTS audit_logs_append_only ON audit_logs_auditlog;")
        cursor.execute("DROP FUNCTION IF EXISTS docuflow_audit_append_only();")


class Migration(migrations.Migration):
    dependencies = [
        ("audit_logs", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(add_trigger, remove_trigger),
    ]
