from db import connection
from .common import CommandError, ensure_exists, format_rows


def list_requisitions(args):
    sql = (
        "SELECT r.requisition_id, r.school_id, sc.name AS school, r.block_id, b.name AS block, "
        "r.level, r.stream_id, ss.name AS stream, r.required_count, r.academic_year, r.status "
        "FROM school_requisitions r "
        "JOIN schools sc ON sc.school_id = r.school_id "
        "JOIN blocks b ON b.block_id = r.block_id "
        "JOIN subject_streams ss ON ss.stream_id = r.stream_id WHERE 1 = 1"
    )
    params = []
    if args.school_id is not None:
        sql += " AND r.school_id = %s"
        params.append(args.school_id)
    if args.block_id is not None:
        sql += " AND r.block_id = %s"
        params.append(args.block_id)
    if args.level:
        sql += " AND r.level = %s"
        params.append(args.level)
    if args.stream_id is not None:
        sql += " AND r.stream_id = %s"
        params.append(args.stream_id)
    if args.academic_year:
        sql += " AND r.academic_year = %s"
        params.append(args.academic_year)
    if args.status:
        sql += " AND r.status = %s"
        params.append(args.status)
    sql += " ORDER BY r.academic_year, b.sequence_no, sc.name"
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
    print(format_rows(rows))


def _check_references(cur, school_id, block_id, stream_id):
    checks = (
        ("schools", "school_id", school_id, "School"),
        ("blocks", "block_id", block_id, "Block"),
        ("subject_streams", "stream_id", stream_id, "Subject stream"),
    )
    for table, column, value, label in checks:
        cur.execute(
            "SELECT {} FROM {} WHERE {} = %s".format(column, table, column), (value,)
        )
        if not cur.fetchone():
            raise CommandError("{} with id {} was not found.".format(label, value))


def _check_duplicate(cur, school_id, block_id, level, stream_id, academic_year, exclude_id=None):
    sql = (
        "SELECT requisition_id FROM school_requisitions WHERE school_id = %s AND block_id = %s "
        "AND level = %s AND stream_id = %s AND academic_year = %s"
    )
    params = [school_id, block_id, level, stream_id, academic_year]
    if exclude_id is not None:
        sql += " AND requisition_id <> %s"
        params.append(exclude_id)
    cur.execute(sql, params)
    if cur.fetchone():
        raise CommandError("An identical requisition already exists.")


def add_requisition(args):
    if args.required_count < 0:
        raise CommandError("required count cannot be negative.")
    with connection() as conn:
        with conn.cursor() as cur:
            _check_references(cur, args.school_id, args.block_id, args.subject_stream_id)
            _check_duplicate(
                cur,
                args.school_id,
                args.block_id,
                args.level,
                args.subject_stream_id,
                args.academic_year,
            )
            cur.execute(
                "INSERT INTO school_requisitions (school_id, block_id, level, stream_id, "
                "required_count, academic_year) VALUES (%s, %s, %s, %s, %s, %s)",
                (
                    args.school_id,
                    args.block_id,
                    args.level,
                    args.subject_stream_id,
                    args.required_count,
                    args.academic_year,
                ),
            )
            requisition_id = cur.lastrowid
    print("Requisition added with id {}.".format(requisition_id))


def update_requisition(args):
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM school_requisitions WHERE requisition_id = %s", (args.id,)
            )
            row = ensure_exists(cur.fetchone(), "Requisition", args.id)
            level = args.level if args.level is not None else row["level"]
            stream_id = (
                args.subject_stream_id
                if args.subject_stream_id is not None
                else row["stream_id"]
            )
            required_count = (
                args.required_count
                if args.required_count is not None
                else row["required_count"]
            )
            status = args.status if args.status is not None else row["status"]
            if required_count < 0:
                raise CommandError("required count cannot be negative.")
            _check_references(cur, row["school_id"], row["block_id"], stream_id)
            _check_duplicate(
                cur,
                row["school_id"],
                row["block_id"],
                level,
                stream_id,
                row["academic_year"],
                exclude_id=args.id,
            )
            cur.execute(
                "UPDATE school_requisitions SET level = %s, stream_id = %s, required_count = %s, "
                "status = %s WHERE requisition_id = %s",
                (level, stream_id, required_count, status, args.id),
            )
    print("Requisition {} updated.".format(args.id))


def delete_requisition(args):
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT requisition_id FROM school_requisitions WHERE requisition_id = %s",
                (args.id,),
            )
            ensure_exists(cur.fetchone(), "Requisition", args.id)
            cur.execute("DELETE FROM school_requisitions WHERE requisition_id = %s", (args.id,))
    print("Requisition {} deleted.".format(args.id))
