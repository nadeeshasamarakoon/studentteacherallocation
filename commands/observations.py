from db import connection
from .common import CommandError, ensure_exists, format_rows, require


def list_observations(args):
    sql = (
        "SELECT o.observation_id, b.teacher_registration_no, sc.name AS school, sb.name AS subject, "
        "b.academic_year, b.block, b.lecturer_code, o.lesson_no, o.mark, o.feedback, o.created_at "
        "FROM observations o "
        "JOIN block_allocations b ON b.block_allocation_id = o.block_allocation_id "
        "JOIN schools sc ON sc.school_id = b.school_id "
        "JOIN subjects sb ON sb.subject_id = b.subject_id "
        "WHERE 1 = 1 "
    )
    params = []
    if args.teacher_registration_no is not None:
        sql += " AND b.teacher_registration_no = %s"
        params.append(args.teacher_registration_no)
    if args.school_id is not None:
        sql += " AND b.school_id = %s"
        params.append(args.school_id)
    if args.subject_id is not None:
        sql += " AND b.subject_id = %s"
        params.append(args.school_id)
    if args.lecturer_code is not None:
        sql += " AND b.lecturer_code = %s"
        params.append(args.lecturer_code)
    if args.academic_year:
        sql += " AND b.academic_year = %s"
        params.append(args.academic_year)
    if args.block is not None:
        sql += " AND b.block = %s"
        params.append(args.block)
    sql += " ORDER BY b.teacher_registration_no, o.created_at"

    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
    print(format_rows(rows))


def enter_observation(args):
    teacher_registration_no = require(args.teacher_registration_no, "Student teacher registration no").strip()
    academic_year = require(args.academic_year, "academic year").strip()
    block = require(args.block, "block").strip()
    lesson_no = require(args.lesson_no, "lesson_no")
    mark = require(args.mark, "mark")
    feedback = require(args.feedback, "feedback").strip()

    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM block_allocations WHERE teacher_registration_no = %s AND academic_year = %s AND block = %s",
                (teacher_registration_no, academic_year, block)
            )
            row = cur.fetchone()
            if not row:
                raise CommandError("No block allocation found for the student teacher {} for the given academic year and block.".format(teacher_registration_no))
            block_id = row["block_allocation_id"]
            
            cur.execute(
                "INSERT INTO observations (block_allocation_id, lesson_no, mark, feedback, observed_date) "
                "VALUES (%s, %s, %s, %s, CURDATE())",
                (block_id, lesson_no, mark, feedback),
            )

    print("Observation added for the student teacher {}.".format(teacher_registration_no))


def update_observation(args):
    observation_id = require(args.observation_id, "id")

    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM observations WHERE observation_id = %s", (observation_id))
            ensure_exists(cur.fetchone(), "Observation", "id", observation_id)

            fields = []
            params = []
            for attribute, column in (
                ("observation_id", "observation_id"),
                ("academic_year", "academic_year"),
                ("block", "block"),
                ("lesson_no", "lesson_no"),
                ("mark", "mark"),
                ("feedback", "feedback"),
            ):
                value = getattr(args, attribute)
                if value is not None:
                    fields.append(column + " = %s")
                    params.append(value)

            if fields:
                params.append(observation_id)
                cur.execute(
                    "UPDATE observations SET {} WHERE observation_id = %s".format(", ".join(fields)), params
                )
    print("Observation {} updated.".format(observation_id))


def delete_observation(args):
    observation_id = require(args.observation_id, "id")

    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT observation_id FROM observations WHERE observation_id = %s", (observation_id))
            ensure_exists(cur.fetchone(), "Observation", "id", observation_id)

            cur.execute("DELETE FROM observations WHERE observation_id = %s", (observation_id))
    print("Observation {} deleted.".format(observation_id))

