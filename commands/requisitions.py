from datetime import date
from db import connection
from .common import CommandError, ensure_exists, format_rows


def list_requisitions(args):
    sql = (
        "SELECT r.requisition_code, sc.name AS school, ss.name AS subject, r.required_count, r.academic_year, r.block "
        "FROM school_requisitions r "
        "JOIN schools sc ON sc.school_id = r.school_id "
        "JOIN subjects ss ON ss.subject_id = r.subject_id WHERE 1 = 1"
    )
    params = []
    if args.code is not None:
        sql += " AND r.requisition_code = %s"
        params.append(args.code.strip())
    if args.school is not None:
        sql += " AND sc.name LIKE %s"
        params.append("%" + args.school.strip() + "%")
    if args.subject is not None:
        sql += " AND ss.name LIKE %s"
        params.append("%" + args.subject.strip() + "%")
    if args.academic_year is not None:
        sql += " AND r.academic_year = %s"
        params.append(args.academic_year.strip())
    if args.block is not None:
        sql += " AND r.block = %s"
        params.append(args.block.strip())
    sql += " ORDER BY r.requisition_code"

    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
    print(format_rows(rows))


def _check_references(cur, school_id, subject_id):
    checks = (
        ("schools", "school_id", school_id, "School"),
        ("subjects", "subject_id", subject_id, "Subject"),
    )
    for table, column, value, label in checks:
        cur.execute(
            "SELECT {} FROM {} WHERE {} = %s".format(column, table, column), (value,)
        )
        if not cur.fetchone():
            raise CommandError("{} with id {} was not found.".format(label, value))


def _check_duplicate(cur, school_id, subject_id, academic_year, block, exclude_code=None):
    sql = (
        "SELECT requisition_code "
        "FROM school_requisitions "
        "WHERE school_id = %s AND subject_id = %s AND academic_year = %s AND block = %s"
    )
    params = [school_id, subject_id, academic_year, block]
    if exclude_code is not None:
        sql += " AND requisition_code <> %s"
        params.append(exclude_code)

    cur.execute(sql, params)
    if cur.fetchone():
        raise CommandError("An identical requisition already exists.")


def add_requisition(args):
    batch = args.batch.strip()
    if batch != 'first' and batch != 'second':
        raise CommandError(
            "Batch should either be 'first' or 'second'"
        )

    block = args.block.strip()
    if block != 'first' and block != 'second':
        raise CommandError(
            "Block should either be 'first' or 'second'"
        )

    academic_year = str(date.today().year - 1 if batch == "second" else date.today().year)

    if args.required_count < 0:
        raise CommandError("required count cannot be negative.")

    with connection() as conn:
        with conn.cursor() as cur:
            _check_references(cur, args.school_id, args.subject_id)
            _check_duplicate(
                cur,
                args.school_id,
                args.subject_id,
                academic_year,
                block
            )

            requisition_code = args.code.strip()
            cur.execute(
                "INSERT INTO school_requisitions (requisition_code, school_id, subject_id, required_count, academic_year, block) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (
                    requisition_code,
                    args.school_id,
                    args.subject_id,
                    args.required_count,
                    academic_year,
                    block
                ),
            )

    print("Requisition added with code {}.".format(requisition_code))


def update_requisition(args):
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM school_requisitions WHERE requisition_code = %s", (args.code)
            )
            row = ensure_exists(cur.fetchone(), "Requisition", "code", args.code)

            required_count = (
                args.required_count
                if args.required_count is not None
                else row["required_count"]
            )
            if required_count < 0:
                raise CommandError("required count cannot be negative.")

            cur.execute(
                "UPDATE school_requisitions SET required_count = %s "
                "WHERE requisition_code = %s",
                (required_count, args.code),
            )
    print("Requisition count of {} updated.".format(args.code))


def delete_requisition(args):
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT requisition_code FROM school_requisitions WHERE requisition_code = %s",
                (args.code),
            )
            ensure_exists(cur.fetchone(), "Requisition", "code", args.code)

            cur.execute("DELETE FROM school_requisitions WHERE requisition_code = %s", (args.code))
    print("Requisition {} deleted.".format(args.code))
