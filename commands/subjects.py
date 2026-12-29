from db import connection
from .common import CommandError, ensure_exists, format_rows, require


def list_subjects(args):
    sql = (
        "SELECT s.subject_id, s.name, s.level "
        "FROM subjects s WHERE 1 = 1"
    )
    params = []
    if args.search:
        sql += " AND (s.name LIKE %s OR s.level LIKE %s)"
        term = "%" + args.search + "%"
        params.extend([term, term])
    sql += " ORDER BY s.subject_id"

    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
    print(format_rows(rows))


def add_subject(args):
    name = require(args.name, "name")
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT subject_id FROM subjects WHERE name = %s", (name))
            if cur.fetchone():
                raise CommandError("A subject with name no '{}' already exists.".format(name))
            cur.execute(
                "INSERT INTO subjects (name, level) "
                "VALUES (%s, %s)",
                (name, args.level),
            )
            subject_id = cur.lastrowid
    print("Subject added with id {}.".format(subject_id))

def delete_subject(args):
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT subject_id FROM subjects WHERE subject_id = %s", (args.id))
            ensure_exists(cur.fetchone(), "Subject", "id", args.id)

            cur.execute(
                "SELECT COUNT(*) AS total FROM classes WHERE primary_subject_id = %s OR secondary_subject_id = %s",
                (args.id, args.id),
            )
            total_classes = cur.fetchone()["total"]
            if total_classes:
                raise CommandError(
                    "Cannot delete subject {}: {} class(es) reference it.".format(args.id, total_classes)
                )

            cur.execute(
                "SELECT COUNT(*) AS total FROM school_requisitions WHERE subject_id = %s",
                (args.id),
            )
            total_requisitions = cur.fetchone()["total"]
            if total_requisitions:
                raise CommandError(
                    "Cannot delete subject {}: {} requisitions(es) reference it.".format(args.id, total_requisitions)
                )

            cur.execute("DELETE FROM subjects WHERE subject_id = %s", (args.id))
    print("Subject {} deleted.".format(args.id))
