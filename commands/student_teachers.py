from db import connection
from .common import CommandError, ensure_exists, format_rows, require


def list_student_teachers(args):
    sql = (
        "SELECT t.teacher_registration_no, t.full_name, t.nic, t.email, t.phone, t.cohort, t.class_code, s.name AS subject "
        "FROM student_teachers t "
        "LEFT JOIN classes c ON c.class_code = t.class_code "
        "LEFT JOIN subjects s ON s.subject_id = c.primary_subject_id WHERE 1 = 1"
    )
    params = []
    if args.registration_no is not None:
        sql += " AND t.teacher_registration_no = %s"
        params.append(args.registration_no.split())
    if args.class_code is not None:
        sql += " AND t.class_code = %s"
        params.append(args.class_code)
    if args.cohort is not None:
        sql += " AND t.cohort = %s"
        params.append(args.cohort)
    if args.search is not None:
        sql += " AND (t.full_name LIKE %s OR t.teacher_registration_no LIKE %s OR t.nic LIKE %s)"
        term = "%" + args.search + "%"
        params.extend([term, term, term])
    sql += " ORDER BY SUBSTRING(t.teacher_registration_no, 1, 9), RIGHT(t.teacher_registration_no, 4)"

    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
    print(format_rows(rows))


def _check_unique(cur, column, value, label, exclude_id=None):
    if value is None:
        return
    sql = "SELECT teacher_registration_no FROM student_teachers WHERE {} = %s".format(column)
    params = [value]
    if exclude_id is not None:
        sql += " AND teacher_registration_no <> %s"
        params.append(exclude_id)
    cur.execute(sql, params)
    if cur.fetchone():
        raise CommandError("A student teacher with {} '{}' already exists.".format(label, value))


# def _check_subject(cur, subject_id):
#     if subject_id is None:
#         return
#     cur.execute("SELECT subject_id FROM subjects WHERE subject_id = %s", (subject_id,))
#     if not cur.fetchone():
#         raise CommandError("Subject with id {} was not found.".format(subject_id))


def _check_class(cur, class_code):
    if class_code is None:
        return
    cur.execute("SELECT class_code FROM classes WHERE class_code = %s", (class_code,))
    if not cur.fetchone():
        raise CommandError("Class with code {} was not found.".format(class_code))


def add_student_teacher(args):
    registration_no = require(args.registration_no, "registration no").split()
    name = require(args.name, "name").split()

    with connection() as conn:
        with conn.cursor() as cur:
            _check_unique(cur, "teacher_registration_no", registration_no, "registration no")
            _check_unique(cur, "nic", args.nic, "NIC")
            _check_class(cur, args.class_code)
            cur.execute(
                "INSERT INTO student_teachers (teacher_registration_no, full_name, nic, email, phone, cohort, class_code) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (
                    registration_no,
                    name,
                    args.nic,
                    args.email,
                    args.phone,
                    args.cohort,
                    args.class_code,
                ),
            )
    print("Student teacher added with registration no {}.".format(registration_no))


def update_student_teacher(args):
    registration_no = args.registration_no.split()
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT teacher_registration_no FROM student_teachers WHERE teacher_registration_no = %s",
                (registration_no),
            )
            ensure_exists(cur.fetchone(), "Student teacher", "teacher_registration_no", registration_no)
            _check_unique(cur, "teacher_registration_no", registration_no, "registration no", registration_no)
            _check_unique(cur, "nic", args.nic, "NIC", registration_no)
            _check_class(cur, args.class_code)
            fields = []
            params = []
            for attribute, column in (
                ("registration_no", "teacher_registration_no"),
                ("name", "full_name"),
                ("nic", "nic"),
                ("email", "email"),
                ("phone", "phone"),
                ("cohort", "cohort"),
                ("class_code", "class_code"),
            ):
                value = getattr(args, attribute)
                if value is not None:
                    fields.append(column + " = %s")
                    params.append(value)
            if not fields:
                raise CommandError("No fields were provided to update.")

            params.append(registration_no)
            cur.execute(
                "UPDATE student_teachers SET {} WHERE teacher_registration_no = %s".format(", ".join(fields)),
                params,
            )
    print("Student teacher {} updated.".format(registration_no))


def delete_student_teacher(args):
    registration_no = args.registration_no.split()

    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT teacher_registration_no FROM student_teachers WHERE teacher_registration_no = %s",
                (registration_no),
            )
            ensure_exists(cur.fetchone(), "Student teacher", "id", args.id)
            cur.execute(
                "SELECT COUNT(*) AS total FROM block_allocations "
                "WHERE teacher_registration_no = %s",
                (registration_no),
            )
            total = cur.fetchone()["total"]
            if total:
                raise CommandError(
                    "Cannot delete student teacher {}: {} block_allocation(s) reference it.".format(
                        registration_no, total
                    )
                )
            cur.execute(
                "DELETE FROM student_teachers WHERE teacher_registration_no = %s", (registration_no)
            )
    print("Student teacher {} deleted.".format(registration_no))
