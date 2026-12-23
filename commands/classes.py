from db import connection
from .common import CommandError, ensure_exists, format_rows, require


def list_classes(args):
    sql = (
        "SELECT c.class_code, ps.name AS primary_subject, ss.name AS secondary_subject "
        "FROM classes c "
        "LEFT JOIN subjects ps ON c.primary_subject_id = ps.subject_id "
        "LEFT JOIN subjects ss ON c.secondary_subject_id = ss.subject_id "
        "WHERE 1 = 1"
    )
    params = []
    if args.search:
        sql += " AND (c.class_code LIKE %s OR ps.name LIKE %s OR ss.name LIKE %s)"
        term = "%" + args.search + "%"
        params.extend([term, term, term])
    sql += " ORDER BY c.class_code"
    with connection() as conn:
        with conn.cursor() as cur:
            print(sql)
            cur.execute(sql, params)
            rows = cur.fetchall()
    print(format_rows(rows))


def add_class(args):
    code = require(args.code, "code")
    primary_subject = require(args.primary_subject, "primary subject").strip()

    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT class_code FROM classes WHERE class_code = %s", (code))
            if cur.fetchone():
                raise CommandError("A class with code '{}' already exists.".format(code))

            cur.execute("SELECT subject_id FROM subjects WHERE name = %s", (primary_subject))
            row = cur.fetchone()
            ensure_exists(row, "Subject", "name", args.primary_subject)
            primary_subject_id = row["subject_id"]

            secondary_subject_id = None
            if args.secondary_subject is not None:
                secondary_subject = args.secondary_subject.strip()
                cur.execute("SELECT subject_id FROM subjects WHERE name = %s", (secondary_subject))
                row = cur.fetchone()
                ensure_exists(row, "Subject", "name", secondary_subject)
                secondary_subject_id = row["subject_id"]

            cur.execute(
                "INSERT INTO classes (class_code, primary_subject_id, secondary_subject_id) "
                "VALUES (%s, %s, %s)",
                (code, primary_subject_id, secondary_subject_id),
            )
            class_code = cur.lastrowid
    print("Class added with code {}.".format(class_code))

def delete_class(args):
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT class_code FROM classes WHERE class_code = %s", (args.code))
            ensure_exists(cur.fetchone(), "Class", "code", args.code)
            cur.execute(
                "SELECT COUNT(*) AS total FROM student_teachers WHERE class_code = %s",
                (args.code),
            )
            total = cur.fetchone()["total"]
            if total:
                raise CommandError(
                    "Cannot delete class {}: {} student_teacher(s) reference it.".format(args.code, total)
                )
            cur.execute("DELETE FROM classes WHERE class_code = %s", (args.code))
    print("Class {} deleted.".format(args.code))
