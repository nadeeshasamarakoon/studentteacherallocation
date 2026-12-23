from db import connection
from .common import CommandError, ensure_exists, format_rows, require


def list_schools(args):
    sql = (
        "SELECT school_id, name, address, city, zone, contact_person, contact_phone, "
        "contact_email, status FROM schools WHERE 1 = 1"
    )
    params = []
    if args.city:
        sql += " AND city LIKE %s"
        params.append("%" + args.city + "%")
    if args.zone:
        sql += " AND zone LIKE %s"
        params.append("%" + args.zone + "%")
    if args.status:
        sql += " AND status = %s"
        params.append(args.status)
    if args.search:
        sql += " AND (name LIKE %s OR contact_person LIKE %s)"
        term = "%" + args.search + "%"
        params.extend([term, term])
    sql += " ORDER BY name"
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
    print(format_rows(rows))


def add_school(args):
    name = require(args.name, "name")
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO schools (name, address, city, zone, contact_person, contact_phone, "
                "contact_email) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (
                    name,
                    args.address,
                    args.city,
                    args.zone,
                    args.contact_person,
                    args.contact_phone,
                    args.contact_email,
                ),
            )
            school_id = cur.lastrowid
    print("School added with id {}.".format(school_id))


def update_school(args):
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT school_id FROM schools WHERE school_id = %s", (args.id,))
            ensure_exists(cur.fetchone(), "School", "id", args.id)
            fields = []
            params = []
            for attribute, column in (
                ("name", "name"),
                ("address", "address"),
                ("city", "city"),
                ("zone", "zone"),
                ("contact_person", "contact_person"),
                ("contact_phone", "contact_phone"),
                ("contact_email", "contact_email"),
                ("status", "status"),
            ):
                value = getattr(args, attribute)
                if value is not None:
                    fields.append(column + " = %s")
                    params.append(value)
            if not fields:
                raise CommandError("No fields were provided to update.")
            params.append(args.id)
            cur.execute(
                "UPDATE schools SET {} WHERE school_id = %s".format(", ".join(fields)), params
            )
    print("School {} updated.".format(args.id))


def delete_school(args):
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT school_id FROM schools WHERE school_id = %s", (args.id,))
            ensure_exists(cur.fetchone(), "School", "id", args.id)
            checks = (
                ("student_teacher_assignments", "assignment(s)"),
                ("school_requisitions", "requisition(s)"),
            )
            for table, label in checks:
                cur.execute(
                    "SELECT COUNT(*) AS total FROM {} WHERE school_id = %s".format(table), (args.id,)
                )
                total = cur.fetchone()["total"]
                if total:
                    raise CommandError(
                        "Cannot delete school {}: {} {} reference it.".format(args.id, total, label)
                    )
            cur.execute("DELETE FROM schools WHERE school_id = %s", (args.id,))
    print("School {} deleted.".format(args.id))
