# attendance/utils.py
import csv
import io
from django.apps import apps
from django.utils import timezone
from django.db import transaction

from academics.models import Student, Subject, Enrollment 

def read_csv_rows(uploaded_file):
    """
    Accepts an UploadedFile/FileField and returns list[dict] via csv.DictReader.
    Handles bytes or text input, strips BOM.
    """
    if hasattr(uploaded_file, 'read'):
        raw = uploaded_file.read()
        if isinstance(raw, bytes):
            text = raw.decode('utf-8-sig')
        else:
            text = raw
        f = io.StringIO(text)
    else:
        # fallback to file path
        f = open(uploaded_file.path, 'r', encoding='utf-8-sig')
    reader = csv.DictReader(f)
    rows = [ {k.strip(): (v.strip() if isinstance(v, str) else v) for k,v in row.items()} for row in reader ]
    try:
        f.close()
    except Exception:
        pass
    return rows

def find_student(student_id=None, email=None):
    """
    Try to find a Student by student_id or by linked user email.
    Returns Student instance or None.
    """
    if student_id:
        s = Student.objects.filter(student_id=student_id).first()
        if s:
            return s
    if email:
        s = Student.objects.filter(user__email__iexact=email).first()
        if s:
            return s
    return None

def find_subject(subject_code=None, subject_name=None):
    if subject_code:
        s = Subject.objects.filter(code__iexact=subject_code).first()
        if s:
            return s
    if subject_name:
        s = Subject.objects.filter(name__iexact=subject_name).first()
        if s:
            return s
    return None

def find_level(level_name_or_id):
    """
    Tries to fetch Level model if it exists in the academics app. If not found, returns None.
    """
    try:
        Level = apps.get_model('academics', 'Level')
    except LookupError:
        return None
    if not level_name_or_id:
        return None
    q = Level.objects.filter(name__iexact=level_name_or_id)
    if q.exists():
        return q.first()
    if str(level_name_or_id).isdigit():
        return Level.objects.filter(id=int(level_name_or_id)).first()
    return None

def validate_and_preview(uploaded_file, create_students=False):
    """
    Read the CSV and validate each row. Returns:
      {
        'rows': [parsed row dicts],
        'errors': [ {row_index, messages: []}, ... ],
        'ok_count': int,
        'bad_count': int
      }
    Expected CSV header fields (recommended):
      student_id, first_name, last_name, email, subject_code, subject_name, level, is_retake
    """
    rows = read_csv_rows(uploaded_file)
    errors = []
    preview_rows = []

    for i, r in enumerate(rows, start=1):
        row_errors = []
        student_id = r.get('student_id') or r.get('id') or r.get('studentid')
        email = r.get('email')
        first_name = r.get('first_name') or r.get('firstname') or r.get('first')
        last_name = r.get('last_name') or r.get('lastname') or r.get('last')
        subject_code = r.get('subject_code') or r.get('subject')
        subject_name = r.get('subject_name') or r.get('subject_name')
        level = r.get('level')
        is_retake = (r.get('is_retake') or r.get('isretake') or '').upper() in ('1','TRUE','YES','Y')

        # Student existence
        student = find_student(student_id=student_id, email=email)
        if not student:
            if not create_students:
                row_errors.append("Student not found (student_id/email). Set create_students=True to auto-create.")
            else:
                if not (first_name and last_name and (student_id or email)):
                    row_errors.append("Not enough data to create student (need first_name, last_name and student_id or email).")

        # Subject existence
        subject = find_subject(subject_code=subject_code, subject_name=subject_name)
        if not subject:
            row_errors.append("Subject not found (subject_code or subject_name).")

        # Level lookup (optional)
        level_obj = find_level(level)

        preview_rows.append({
            'row_number': i,
            'raw': r,
            'student_found': bool(student),
            'subject_found': bool(subject),
            'level_found': bool(level_obj),
            'errors': row_errors,
            'student_obj': student and student.id,
            'subject_obj': subject and subject.id,
            'level_obj': level_obj and level_obj.id,
            'is_retake': is_retake,
        })
        if row_errors:
            errors.append({'row_number': i, 'messages': row_errors})

    ok_count = len(preview_rows) - len(errors)
    return {
        'rows': preview_rows,
        'errors': errors,
        'ok_count': ok_count,
        'bad_count': len(errors),
        'total': len(preview_rows)
    }


def commit_import(csv_import_instance, create_students=False, create_missing_subjects=False):
    """
    Given a CSVImport instance with a file, parse and create Enrollment rows.
    This function updates csv_import_instance.processed, .summary and .errors and returns summary dict.

    IMPORTANT: This runs inside a transaction.atomic block to avoid partial imports.
    If create_students==True, the function will try to create Students (basic) when missing.
    If create_missing_subjects==True, it will attempt to create Subject rows (use with caution).
    """
    rows = read_csv_rows(csv_import_instance.file)
    summary = { 'created_enrollments': 0, 'skipped': 0, 'errors': [] }

    from django.contrib.auth import get_user_model
    User = get_user_model()

    try:
        with transaction.atomic():
            for i, r in enumerate(rows, start=1):
                student_id = r.get('student_id') or r.get('id')
                email = r.get('email')
                first_name = r.get('first_name') or r.get('firstname') or ''
                last_name = r.get('last_name') or r.get('lastname') or ''
                subject_code = r.get('subject_code') or r.get('subject')
                subject_name = r.get('subject_name') or None
                level_key = r.get('level') or None
                is_retake = (r.get('is_retake') or '').upper() in ('1','TRUE','YES','Y')

                student = find_student(student_id=student_id, email=email)
                if not student and create_students:
                    # Create a barebones User + Student (adapt if your Student needs other fields)
                    try:
                        username = student_id or (email.split('@')[0] if email else f'student_{timezone.now().timestamp()}')
                        user, _ = User.objects.get_or_create(username=username, defaults={
                            'email': email or '',
                            'first_name': first_name,
                            'last_name': last_name,
                        })
                        # create Student instance
                        StudentModel = apps.get_model('academics', 'Student')
                        student = StudentModel.objects.create(user=user, student_id=student_id or username)
                    except Exception as e:
                        summary['errors'].append({'row': i, 'error': f"Failed to create student: {e}"})
                        summary['skipped'] += 1
                        continue

                subject = find_subject(subject_code=subject_code, subject_name=subject_name)
                if not subject:
                    if create_missing_subjects and subject_name:
                        SubjectModel = apps.get_model('academics', 'Subject')
                        subject, _ = SubjectModel.objects.get_or_create(name=subject_name, defaults={'code': subject_code or ''})
                    else:
                        summary['errors'].append({'row': i, 'error': "Subject not found"})
                        summary['skipped'] += 1
                        continue

                level_obj = find_level(level_key)  # can be None

                # Create enrollment (or get existing)
                try:
                    enrollment_defaults = {}
                    if level_obj:
                        enrollment_defaults['level'] = level_obj
                    enrollment, created = Enrollment.objects.get_or_create(
                        student=student,
                        subject=subject,
                        defaults=enrollment_defaults
                    )
                    if created:
                        summary['created_enrollments'] += 1
                    else:
                        summary['skipped'] += 1
                except Exception as e:
                    summary['errors'].append({'row': i, 'error': str(e)})
                    summary['skipped'] += 1

            csv_import_instance.processed = True
            csv_import_instance.summary = summary
            csv_import_instance.errors = summary['errors'] if summary['errors'] else None
            csv_import_instance.save()
    except Exception as e:
        # Fatal error
        csv_import_instance.errors = [{"fatal": str(e)}]
        csv_import_instance.processed = False
        csv_import_instance.save()
        summary['errors'].append({'fatal': str(e)})

    return summary
