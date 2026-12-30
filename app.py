import argparse
import sys

import pymysql

from db import init_db
from commands import allocations, lecturers, observations, subjects, classes, requisitions, schools, student_teachers
from commands.common import CommandError

# sample comment

def build_parser():
    parser = argparse.ArgumentParser(
        prog="app.py",
        description="Student Teacher Allocation & Evaluation System - CLI CRUD tool",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init-db", help="Create the database, tables and reference data").set_defaults(
        func=lambda args: init_db()
    )

    _lecturer_commands(sub)
    _subject_commands(sub)
    _class_commands(sub)
    _school_commands(sub)
    _student_teacher_commands(sub)
    _requisition_commands(sub)
    _block_allocation_commands(sub)
    _observation_commands(sub)

    return parser


def _lecturer_commands(sub):
    p = sub.add_parser("list-lecturers", help="List lecturers")
    p.add_argument("--search")
    p.set_defaults(func=lecturers.list_lecturers)

    p = sub.add_parser("add-lecturer", help="Add a lecturer")
    p.add_argument("--code", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--email")
    p.add_argument("--phone")
    p.add_argument("--status", required=True)
    p.add_argument("--preferred-city", action="append")
    p.set_defaults(func=lecturers.add_lecturer)

    p = sub.add_parser("update-lecturer", help="Update a lecturer")
    p.add_argument("--code", required=True)
    p.add_argument("--name")
    p.add_argument("--email")
    p.add_argument("--phone")
    p.add_argument("--preferred-city", action="append")
    p.set_defaults(func=lecturers.update_lecturer)

    p = sub.add_parser("delete-lecturer", help="Delete a lecturer")
    p.add_argument("--code", required=True)
    p.set_defaults(func=lecturers.delete_lecturer)

def _subject_commands(sub):
    p = sub.add_parser("list-subjects", help="List subjects")
    p.add_argument("--search")
    p.set_defaults(func=subjects.list_subjects)

    p = sub.add_parser("add-subject", help="Add a subject")
    p.add_argument("--name", required=True)
    p.add_argument("--level", required=True)
    p.set_defaults(func=subjects.add_subject)

    p = sub.add_parser("delete-subject", help="Delete a subject")
    p.add_argument("--id", type=int, required=True)
    p.set_defaults(func=subjects.delete_subject)

def _class_commands(sub):
    p = sub.add_parser("list-classes", help="List classes")
    p.add_argument("--search")
    p.set_defaults(func=classes.list_classes)

    p = sub.add_parser("add-class", help="Add a class")
    p.add_argument("--code", required=True)
    p.add_argument("--primary-subject", required=True)
    p.add_argument("--secondary-subject")
    p.set_defaults(func=classes.add_class)

    p = sub.add_parser("delete-class", help="Delete a class")
    p.add_argument("--code", required=True)
    p.set_defaults(func=classes.delete_class)

def _school_commands(sub):
    p = sub.add_parser("list-schools", help="List schools")
    p.add_argument("--city")
    p.add_argument("--zone")
    p.add_argument("--search")
    p.set_defaults(func=schools.list_schools)

    p = sub.add_parser("add-school", help="Add a school")
    p.add_argument("--name", required=True)
    p.add_argument("--address")
    p.add_argument("--city")
    p.add_argument("--zone")
    p.add_argument("--contact-person")
    p.add_argument("--contact-phone")
    p.add_argument("--contact-email")
    p.set_defaults(func=schools.add_school)

    p = sub.add_parser("update-school", help="Update a school")
    p.add_argument("--id", type=int, required=True)
    p.add_argument("--name")
    p.add_argument("--address")
    p.add_argument("--city")
    p.add_argument("--zone")
    p.add_argument("--contact-person")
    p.add_argument("--contact-phone")
    p.add_argument("--contact-email")
    p.set_defaults(func=schools.update_school)

    p = sub.add_parser("delete-school", help="Delete a school")
    p.add_argument("--id", type=int, required=True)
    p.set_defaults(func=schools.delete_school)


def _student_teacher_commands(sub):
    p = sub.add_parser("list-student-teachers", help="List student teachers")
    p.add_argument("--registration-no")
    p.add_argument("--class-code")
    p.add_argument("--cohort")
    p.add_argument("--search")
    p.set_defaults(func=student_teachers.list_student_teachers)

    p = sub.add_parser("add-student-teacher", help="Add a student teacher")
    p.add_argument("--registration-no", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--nic")
    p.add_argument("--email")
    p.add_argument("--phone")
    p.add_argument("--cohort")
    p.add_argument("--subject-id", type=int)
    p.set_defaults(func=student_teachers.add_student_teacher)

    p = sub.add_parser("update-student-teacher", help="Update a student teacher")
    p.add_argument("--registration-no", required=True)
    p.add_argument("--name")
    p.add_argument("--nic")
    p.add_argument("--email")
    p.add_argument("--phone")
    p.add_argument("--cohort")
    p.add_argument("--subject-id", type=int)
    p.set_defaults(func=student_teachers.update_student_teacher)

    p = sub.add_parser("delete-student-teacher", help="Delete a student teacher")
    p.add_argument("--registration-no", required=True)
    p.set_defaults(func=student_teachers.delete_student_teacher)


def _requisition_commands(sub):
    p = sub.add_parser("list-requisitions", help="List school requisitions")
    p.add_argument("--code")
    p.add_argument("--school")
    p.add_argument("--subject")
    p.add_argument("--batch")
    p.add_argument("--academic-year")
    p.add_argument("--block")
    p.set_defaults(func=requisitions.list_requisitions)

    p = sub.add_parser("add-requisition", help="Add a school requisition")
    p.add_argument("--code", required=True)
    p.add_argument("--school-id", type=int, required=True)
    p.add_argument("--subject-id", type=int, required=True)
    p.add_argument("--required-count", type=int, required=True)
    p.add_argument("--batch", required=True)
    p.add_argument("--block", required=True)
    p.set_defaults(func=requisitions.add_requisition)

    p = sub.add_parser("update-requisition", help="Update a school requisition")
    p.add_argument("--code", required=True)
    p.add_argument("--required-count", type=int)
    p.set_defaults(func=requisitions.update_requisition)

    p = sub.add_parser("delete-requisition", help="Delete a school requisition")
    p.add_argument("--code", required=True)
    p.set_defaults(func=requisitions.delete_requisition)

def _block_allocation_commands(sub):
    p = sub.add_parser("list-block-allocations", help="List student teacher allocations")
    p.add_argument("--teacher-registration-no")
    p.add_argument("--lecturer-code")
    p.add_argument("--school-id", type=int)
    p.add_argument("--block")
    p.add_argument("--academic-year")
    p.set_defaults(func=allocations.list_block_allocations)

    p = sub.add_parser("create-block-allocations", help="Allocate student teachers of the given batch for the given block")
    p.add_argument("--batch", required=True, help="Batch of the current year. Values : first|second")
    p.add_argument("--block", required=True, help="Block that should be created. Values : first|second")
    p.set_defaults(func=allocations.create_block_allocations)

    p = sub.add_parser("delete-block-allocations", help="Delete all allocations for a given block of a given batch")
    p.add_argument("--batch", required=True)
    p.add_argument("--block", required=True)
    p.set_defaults(func=allocations.delete_block_allocations)


def _observation_commands(sub):
    p = sub.add_parser("list-observations", help="List student teacher observations")
    p.add_argument("--teacher-registration-no")
    p.add_argument("--lecturer-code")
    p.add_argument("--school-id")
    p.add_argument("--subject-id")
    p.add_argument("--academic-year")
    p.add_argument("--block")
    p.set_defaults(func=observations.list_observations)

    p = sub.add_parser("list-highest-marks", help="List student teacher observations")
    p.add_argument("--academic-year")
    p.add_argument("--block")
    p.set_defaults(func=observations.list_observations)

    p = sub.add_parser("enter-observation", help="Enter student teacher observations")
    p.add_argument("--teacher-registration-no", required=True)
    p.add_argument("--academic-year", required=True)
    p.add_argument("--block", required=True)
    p.add_argument("--lesson-no", required=True)
    p.add_argument("--mark", required=True)
    p.add_argument("--feedback", required=True)
    p.set_defaults(func=observations.enter_observation)

    p = sub.add_parser("update-observation", help="Update student teacher observations")
    p.add_argument("--observation-id", required=True)
    p.add_argument("--academic-year")
    p.add_argument("--block")
    p.add_argument("--lesson-no")
    p.add_argument("--mark")
    p.add_argument("--feedback")
    p.set_defaults(func=observations.update_observation)

    p = sub.add_parser("delete-observation", help="Delete student teacher observations")
    p.add_argument("--observation-id", required=True)
    p.set_defaults(func=observations.delete_observation)


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        args.func(args)
    except CommandError as exc:
        print("Error: {}".format(exc), file=sys.stderr)
        return 1
    except pymysql.err.IntegrityError as exc:
        print("Database constraint error: {}".format(exc), file=sys.stderr)
        return 1
    except pymysql.err.OperationalError as exc:
        print("Database connection error: {}".format(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
