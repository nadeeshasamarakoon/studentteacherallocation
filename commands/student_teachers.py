from db import connection
from .common import CommandError, ensure_exists, format_rows, require


def list_student_teachers(args):
    sql = (
        "SELECT st.student_teacher_id, st.registration_no, st.full_name, st.nic, st.email, "
        "st.phone, st.cohort, st.stream_id, ss.name AS stream, st.secondary_specialization, "
        "st.status FROM student_teachers st "
        "LEFT JOIN subject_streams ss ON ss.stream_id = st.stream_id WHERE 1 = 1"
    )
    params = []
    if args.stream_id is not None:
        sql += " AND st.stream_id = %s"
        params.append(args.stream_id)
    if args.cohort:
        sql += " AND st.cohort = %s"
        params.append(args.cohort)
    if args.status:
        sql += " AND st.status = %s"
        params.append(args.status)
    if args.search:
        sql += " AND (st.full_name LIKE %s OR st.registration_no LIKE %s OR st.nic LIKE %s)"
        term = "%" + args.search + "%"
        params.extend([term, term, term])
    sql += " ORDER BY st.full_name"
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
    print(format_rows(rows))


def _check_unique(cur, column, value, label, exclude_id=None):
    if value is None:
        return
    sql = "SELECT student_teacher_id FROM student_teachers WHERE {} = %s".format(column)
    params = [value]
    if exclude_id is not None:
        sql += " AND student_teacher_id <> %s"
        params.append(exclude_id)
    cur.execute(sql, params)
    if cur.fetchone():
        raise CommandError("A student teacher with {} '{}' already exists.".format(label, value))


def _check_stream(cur, stream_id):
    if stream_id is None:
        return
    cur.execute("SELECT stream_id FROM subject_streams WHERE stream_id = %s", (stream_id,))
    if not cur.fetchone():
        raise CommandError("Subject stream with id {} was not found.".format(stream_id))


def add_student_teacher(args):
    registration_no = require(args.registration_no, "registration no")
    name = require(args.name, "name")
    with connection() as conn:
        with conn.cursor() as cur:
            _check_unique(cur, "registration_no", registration_no, "registration no")
            _check_unique(cur, "nic", args.nic, "NIC")
            _check_stream(cur, args.stream_id)
            cur.execute(
                "INSERT INTO student_teachers (registration_no, full_name, nic, email, phone, "
                "cohort, stream_id, secondary_specialization) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                (
                    registration_no,
                    name,
                    args.nic,
                    args.email,
                    args.phone,
                    args.cohort,
                    args.stream_id,
                    args.secondary_specialization,
                ),
            )
            student_id = cur.lastrowid
    print("Student teacher added with id {}.".format(student_id))


def update_student_teacher(args):
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT student_teacher_id FROM student_teachers WHERE student_teacher_id = %s",
                (args.id,),
            )
            ensure_exists(cur.fetchone(), "Student teacher", args.id)
            _check_unique(cur, "registration_no", args.registration_no, "registration no", args.id)
            _check_unique(cur, "nic", args.nic, "NIC", args.id)
            _check_stream(cur, args.stream_id)
            fields = []
            params = []
            for attribute, column in (
                ("registration_no", "registration_no"),
                ("name", "full_name"),
                ("nic", "nic"),
                ("email", "email"),
                ("phone", "phone"),
                ("cohort", "cohort"),
                ("stream_id", "stream_id"),
                ("secondary_specialization", "secondary_specialization"),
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
                "UPDATE student_teachers SET {} WHERE student_teacher_id = %s".format(
                    ", ".join(fields)
                ),
                params,
            )
    print("Student teacher {} updated.".format(args.id))


def delete_student_teacher(args):
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT student_teacher_id FROM student_teachers WHERE student_teacher_id = %s",
                (args.id,),
            )
            ensure_exists(cur.fetchone(), "Student teacher", args.id)
            cur.execute(
                "SELECT COUNT(*) AS total FROM student_teacher_assignments "
                "WHERE student_teacher_id = %s",
                (args.id,),
            )
            total = cur.fetchone()["total"]
            if total:
                raise CommandError(
                    "Cannot delete student teacher {}: {} assignment(s) reference it.".format(
                        args.id, total
                    )
                )
            cur.execute(
                "DELETE FROM student_teachers WHERE student_teacher_id = %s", (args.id,)
            )
    print("Student teacher {} deleted.".format(args.id))
