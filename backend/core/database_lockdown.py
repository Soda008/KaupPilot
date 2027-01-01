"""Keeps Supabase's public web API away from Django's tables."""

from django.db import connections

LOCKDOWN_SQL = """
DO $$
DECLARE
    item record;
    api_role text;
BEGIN
    FOR item IN
        SELECT c.oid::regclass AS name, c.relkind, c.relrowsecurity
        FROM pg_class c
        WHERE c.relnamespace = 'public'::regnamespace
          AND c.relkind IN ('r', 'p', 'S')
          AND pg_get_userbyid(c.relowner) = current_user
    LOOP
        IF item.relkind <> 'S' AND NOT item.relrowsecurity THEN
            EXECUTE format('ALTER TABLE %s ENABLE ROW LEVEL SECURITY', item.name);
        END IF;
        FOR api_role IN
            SELECT rolname FROM pg_roles
            WHERE rolname IN ('anon', 'authenticated', 'service_role')
        LOOP
            EXECUTE format(
                'REVOKE ALL ON %s %s FROM %I',
                CASE WHEN item.relkind = 'S' THEN 'SEQUENCE' ELSE 'TABLE' END, item.name, api_role
            );
        END LOOP;
    END LOOP;
END $$;
"""


def lock_down_tables(using, **kwargs):
    """Runs after every migrate, so new tables are covered automatically.

    Row level security with no policies blocks every role except the tables'
    owner, which is the role Django connects as.
    """
    connection = connections[using]
    if connection.vendor == 'postgresql':
        with connection.cursor() as cursor:
            cursor.execute(LOCKDOWN_SQL)
