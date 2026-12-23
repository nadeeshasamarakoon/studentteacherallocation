from db import connection
from .common import CommandError, ensure_exists, format_rows


def list_assignments(args):
    sql = (
        "SELECT a.assignment_id, a.student_teacher_id, st.full_name AS student_teacher, "
        "a.lecturer_id, l.full_name AS lecturer, a.school_id, sc.name AS school, "
        "a.block_id, b.name AS block, a.academic_year, a.assigned_date, a.status "
        "FROM student_teacher_assignments a "
        "JOIN student_teachers st ON st.student_teacher_id = a.student_teacher_id "
        "JOIN lecturers l ON l.lecturer_id = a.lecturer_id "
        "JOIN schools sc ON sc.school_id = a.school_id "
        "JOIN blocks b ON b.block_id = a.block_id WHERE 1 = 1"
    )
    params = []
    if args.lecturer_id is not None:
        sql += " AND a.lecturer_id = %s"
        params.append(args.lecturer_id)
    if args.student_teacher_id is not None:
        sql += " AND a.student_teacher_id = %s"
        params.append(args.student_teacher_id)
    if args.school_id is not None:
        sql += " AND a.school_id = %s"
        params.append(args.school_id)
    if args.block_id is not None:
        sql += " AND a.block_id = %s"
        params.append(args.block_id)
    if args.academic_year:
        sql += " AND a.academic_year = %s"
        params.append(args.academic_year)
    sql += " ORDER BY a.academic_year, b.sequence_no, sc.name, st.full_name"
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
    print(format_rows(rows))


def _validate(cur, student_id, lecturer_id, school_id, block_id, academic_year, exclude_id=None):
    checks = (
        ("student_teachers", "student_teacher_id", student_id, "Student teacher"),
        ("lecturers", "lecturer_id", lecturer_id, "Lecturer"),
        ("schools", "school_id", school_id, "School"),
        ("blocks", "block_id", block_id, "Block"),
    )
    for table, column, value, label in checks:
        cur.execute(
            "SELECT {} FROM {} WHERE {} = %s".format(column, table, column), (value,)
        )
        if not cur.fetchone():
            raise CommandError("{} with id {} was not found.".format(label, value))

    exclusion = ""
    if exclude_id is not None:
        exclusion = " AND assignment_id <> %s"

    duplicate_params = [student_id, block_id, academic_year]
    if exclude_id is not None:
        duplicate_params.append(exclude_id)
    cur.execute(
        "SELECT assignment_id FROM student_teacher_assignments "
        "WHERE student_teacher_id = %s AND block_id = %s AND academic_year = %s "
        "AND status <> 'cancelled'" + exclusion,
        duplicate_params,
    )
    if cur.fetchone():
        raise CommandError(
            "Student teacher {} is already assigned in this block and academic year.".format(
                student_id
            )
        )

    repetition_params = [student_id, lecturer_id, academic_year, block_id]
    if exclude_id is not None:
        repetition_params.append(exclude_id)
    cur.execute(
        "SELECT a.assignment_id, b.name AS block FROM student_teacher_assignments a "
        "JOIN blocks b ON b.block_id = a.block_id "
        "WHERE a.student_teacher_id = %s AND a.lecturer_id = %s AND a.academic_year = %s "
        "AND a.block_id <> %s AND a.status <> 'cancelled'" + exclusion,
        repetition_params,
    )
    repeated = cur.fetchone()
    if repeated:
        raise CommandError(
            "Supervisor non-repetition rule: this student teacher is already supervised by "
            "this lecturer in {}.".format(repeated["block"])
        )

    capacity_params = [school_id, block_id, lecturer_id, academic_year]
    if exclude_id is not None:
        capacity_params.append(exclude_id)
    cur.execute(
        "SELECT COUNT(*) AS total FROM student_teacher_assignments "
        "WHERE school_id = %s AND block_id = %s AND lecturer_id = %s AND academic_year = %s "
        "AND status <> 'cancelled'" + exclusion,
        capacity_params,
    )
    if cur.fetchone()["total"] >= 10:
        raise CommandError(
            "Group capacity exceeded: a group (school, block, lecturer, academic year) may "
            "contain at most 10 student teachers."
        )


def add_assignment(args):
    with connection() as conn:
        with conn.cursor() as cur:
            _validate(
                cur,
                args.student_teacher_id,
                args.lecturer_id,
                args.school_id,
                args.block_id,
                args.academic_year,
            )
            cur.execute(
                "INSERT INTO student_teacher_assignments (student_teacher_id, lecturer_id, "
                "school_id, block_id, academic_year, assigned_date) "
                "VALUES (%s, %s, %s, %s, %s, CURDATE())",
                (
                    args.student_teacher_id,
                    args.lecturer_id,
                    args.school_id,
                    args.block_id,
                    args.academic_year,
                ),
            )
            assignment_id = cur.lastrowid
    print("Assignment added with id {}.".format(assignment_id))


def update_assignment(args):
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM student_teacher_assignments WHERE assignment_id = %s", (args.id,)
            )
            row = ensure_exists(cur.fetchone(), "Assignment", "id", args.id)
            lecturer_id = args.lecturer_id if args.lecturer_id is not None else row["lecturer_id"]
            school_id = args.school_id if args.school_id is not None else row["school_id"]
            block_id = args.block_id if args.block_id is not None else row["block_id"]
            status = args.status if args.status is not None else row["status"]
            if args.lecturer_id is not None or args.school_id is not None or args.block_id is not None:
                _validate(
                    cur,
                    row["student_teacher_id"],
                    lecturer_id,
                    school_id,
                    block_id,
                    row["academic_year"],
                    exclude_id=args.id,
                )
            cur.execute(
                "UPDATE student_teacher_assignments SET lecturer_id = %s, school_id = %s, "
                "block_id = %s, status = %s WHERE assignment_id = %s",
                (lecturer_id, school_id, block_id, status, args.id),
            )
    print("Assignment {} updated.".format(args.id))


def delete_assignment(args):
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT assignment_id FROM student_teacher_assignments WHERE assignment_id = %s",
                (args.id,),
            )
            ensure_exists(cur.fetchone(), "Assignment", "id", args.id)
            cur.execute(
                "SELECT COUNT(*) AS total FROM observations WHERE assignment_id = %s", (args.id,)
            )
            total = cur.fetchone()["total"]
            if total:
                raise CommandError(
                    "Cannot delete assignment {}: {} observation(s) reference it.".format(
                        args.id, total
                    )
                )
            cur.execute(
                "DELETE FROM student_teacher_assignments WHERE assignment_id = %s", (args.id,)
            )
    print("Assignment {} deleted.".format(args.id))
