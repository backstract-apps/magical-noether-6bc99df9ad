from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_session_attendance(
    request: Request,
    db: Session,
):

    query = db.query(models.SessionAttendance)

    session_attendance_all = query.all()
    session_attendance_all = (
        [new_data.to_dict() for new_data in session_attendance_all]
        if session_attendance_all
        else session_attendance_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"session_attendance_all": session_attendance_all},
    }
    return res


async def get_session_attendance_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.SessionAttendance)
    query = query.filter(and_(models.SessionAttendance.id == id))

    session_attendance_one = query.first()

    session_attendance_one = (
        (
            session_attendance_one.to_dict()
            if hasattr(session_attendance_one, "to_dict")
            else vars(session_attendance_one)
        )
        if session_attendance_one
        else session_attendance_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"session_attendance_one": session_attendance_one},
    }
    return res


async def post_session_attendance(
    request: Request,
    db: Session,
    raw_data: schemas.PostSessionAttendance,
):
    student_id: Union[int, float] = raw_data.student_id
    live_session_id: Union[int, float] = raw_data.live_session_id
    attended_at_dt: str = convert_to_datetime(raw_data.attended_at_dt)

    record_to_be_added = {
        "student_id": student_id,
        "attended_at_dt": attended_at_dt,
        "live_session_id": live_session_id,
    }
    new_session_attendance = models.SessionAttendance(**record_to_be_added)
    db.add(new_session_attendance)
    db.commit()
    db.refresh(new_session_attendance)
    session_attendance_inserted_record = new_session_attendance.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "session_attendance_inserted_record": session_attendance_inserted_record
        },
    }
    return res


async def put_session_attendance_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutSessionAttendanceId,
):
    id: str = raw_data.id
    student_id: Union[int, float] = raw_data.student_id
    live_session_id: Union[int, float] = raw_data.live_session_id
    attended_at_dt: str = convert_to_datetime(raw_data.attended_at_dt)

    query = db.query(models.SessionAttendance)
    query = query.filter(and_(models.SessionAttendance.id == id))
    session_attendance_edited_record = query.first()

    if session_attendance_edited_record:
        for key, value in {
            "id": id,
            "student_id": student_id,
            "attended_at_dt": attended_at_dt,
            "live_session_id": live_session_id,
        }.items():
            setattr(session_attendance_edited_record, key, value)

        db.commit()

        db.refresh(session_attendance_edited_record)

        session_attendance_edited_record = (
            session_attendance_edited_record.to_dict()
            if hasattr(session_attendance_edited_record, "to_dict")
            else vars(session_attendance_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"session_attendance_edited_record": session_attendance_edited_record},
    }
    return res


async def delete_session_attendance_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.SessionAttendance)
    query = query.filter(and_(models.SessionAttendance.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        session_attendance_deleted = record_to_delete.to_dict()
    else:
        session_attendance_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"session_attendance_deleted": session_attendance_deleted},
    }
    return res


async def get_course_progress(
    request: Request,
    db: Session,
):

    query = db.query(models.CourseProgress)

    course_progress_all = query.all()
    course_progress_all = (
        [new_data.to_dict() for new_data in course_progress_all]
        if course_progress_all
        else course_progress_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"course_progress_all": course_progress_all},
    }
    return res


async def get_course_progress_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.CourseProgress)
    query = query.filter(and_(models.CourseProgress.id == id))

    course_progress_one = query.first()

    course_progress_one = (
        (
            course_progress_one.to_dict()
            if hasattr(course_progress_one, "to_dict")
            else vars(course_progress_one)
        )
        if course_progress_one
        else course_progress_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"course_progress_one": course_progress_one},
    }
    return res


async def post_course_progress(
    request: Request,
    db: Session,
    raw_data: schemas.PostCourseProgress,
):
    enrollment_id: Union[int, float] = raw_data.enrollment_id
    progress_percent: Union[int, float] = raw_data.progress_percent
    last_accessed_at_dt: str = convert_to_datetime(raw_data.last_accessed_at_dt)

    record_to_be_added = {
        "enrollment_id": enrollment_id,
        "progress_percent": progress_percent,
        "last_accessed_at_dt": last_accessed_at_dt,
    }
    new_course_progress = models.CourseProgress(**record_to_be_added)
    db.add(new_course_progress)
    db.commit()
    db.refresh(new_course_progress)
    course_progress_inserted_record = new_course_progress.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"course_progress_inserted_record": course_progress_inserted_record},
    }
    return res


async def put_course_progress_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutCourseProgressId,
):
    id: str = raw_data.id
    enrollment_id: Union[int, float] = raw_data.enrollment_id
    progress_percent: Union[int, float] = raw_data.progress_percent
    last_accessed_at_dt: str = convert_to_datetime(raw_data.last_accessed_at_dt)

    query = db.query(models.CourseProgress)
    query = query.filter(and_(models.CourseProgress.id == id))
    course_progress_edited_record = query.first()

    if course_progress_edited_record:
        for key, value in {
            "id": id,
            "enrollment_id": enrollment_id,
            "progress_percent": progress_percent,
            "last_accessed_at_dt": last_accessed_at_dt,
        }.items():
            setattr(course_progress_edited_record, key, value)

        db.commit()

        db.refresh(course_progress_edited_record)

        course_progress_edited_record = (
            course_progress_edited_record.to_dict()
            if hasattr(course_progress_edited_record, "to_dict")
            else vars(course_progress_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"course_progress_edited_record": course_progress_edited_record},
    }
    return res


async def get_courses(
    request: Request,
    db: Session,
):

    query = db.query(models.Courses)

    courses_all = query.all()
    courses_all = (
        [new_data.to_dict() for new_data in courses_all] if courses_all else courses_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"courses_all": courses_all},
    }
    return res


async def get_enrollments(
    request: Request,
    db: Session,
):

    query = db.query(models.Enrollments)

    enrollments_all = query.all()
    enrollments_all = (
        [new_data.to_dict() for new_data in enrollments_all]
        if enrollments_all
        else enrollments_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"enrollments_all": enrollments_all},
    }
    return res


async def get_profiles(
    request: Request,
    db: Session,
):

    query = db.query(models.Profiles)

    profiles_all = query.all()
    profiles_all = (
        [new_data.to_dict() for new_data in profiles_all]
        if profiles_all
        else profiles_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_all": profiles_all},
    }
    return res


async def get_recordings(
    request: Request,
    db: Session,
):

    query = db.query(models.Recordings)

    recordings_all = query.all()
    recordings_all = (
        [new_data.to_dict() for new_data in recordings_all]
        if recordings_all
        else recordings_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"recordings_all": recordings_all},
    }
    return res


async def get_recording_views(
    request: Request,
    db: Session,
):

    query = db.query(models.RecordingViews)

    recording_views_all = query.all()
    recording_views_all = (
        [new_data.to_dict() for new_data in recording_views_all]
        if recording_views_all
        else recording_views_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"recording_views_all": recording_views_all},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_notifications(
    request: Request,
    db: Session,
):

    query = db.query(models.Notifications)

    notifications_all = query.all()
    notifications_all = (
        [new_data.to_dict() for new_data in notifications_all]
        if notifications_all
        else notifications_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_all": notifications_all},
    }
    return res


async def get_live_sessions(
    request: Request,
    db: Session,
):

    query = db.query(models.LiveSessions)

    live_sessions_all = query.all()
    live_sessions_all = (
        [new_data.to_dict() for new_data in live_sessions_all]
        if live_sessions_all
        else live_sessions_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"live_sessions_all": live_sessions_all},
    }
    return res


async def get_study_materials(
    request: Request,
    db: Session,
):

    query = db.query(models.StudyMaterials)

    study_materials_all = query.all()
    study_materials_all = (
        [new_data.to_dict() for new_data in study_materials_all]
        if study_materials_all
        else study_materials_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"study_materials_all": study_materials_all},
    }
    return res


async def get_notifications_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Notifications)
    query = query.filter(and_(models.Notifications.id == id))

    notifications_one = query.first()

    notifications_one = (
        (
            notifications_one.to_dict()
            if hasattr(notifications_one, "to_dict")
            else vars(notifications_one)
        )
        if notifications_one
        else notifications_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_one": notifications_one},
    }
    return res


async def get_enrollments_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Enrollments)
    query = query.filter(and_(models.Enrollments.id == id))

    enrollments_one = query.first()

    enrollments_one = (
        (
            enrollments_one.to_dict()
            if hasattr(enrollments_one, "to_dict")
            else vars(enrollments_one)
        )
        if enrollments_one
        else enrollments_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"enrollments_one": enrollments_one},
    }
    return res


async def post_enrollments(
    request: Request,
    db: Session,
    raw_data: schemas.PostEnrollments,
):
    student_id: Union[int, float] = raw_data.student_id
    course_id: Union[int, float] = raw_data.course_id
    enrolled_at_dt: str = convert_to_datetime(raw_data.enrolled_at_dt)
    status: str = raw_data.status

    record_to_be_added = {
        "status": status,
        "course_id": course_id,
        "student_id": student_id,
        "enrolled_at_dt": enrolled_at_dt,
    }
    new_enrollments = models.Enrollments(**record_to_be_added)
    db.add(new_enrollments)
    db.commit()
    db.refresh(new_enrollments)
    enrollments_inserted_record = new_enrollments.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"enrollments_inserted_record": enrollments_inserted_record},
    }
    return res


async def put_enrollments_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutEnrollmentsId,
):
    id: str = raw_data.id
    student_id: Union[int, float] = raw_data.student_id
    course_id: Union[int, float] = raw_data.course_id
    enrolled_at_dt: str = convert_to_datetime(raw_data.enrolled_at_dt)
    status: str = raw_data.status

    query = db.query(models.Enrollments)
    query = query.filter(and_(models.Enrollments.id == id))
    enrollments_edited_record = query.first()

    if enrollments_edited_record:
        for key, value in {
            "id": id,
            "status": status,
            "course_id": course_id,
            "student_id": student_id,
            "enrolled_at_dt": enrolled_at_dt,
        }.items():
            setattr(enrollments_edited_record, key, value)

        db.commit()

        db.refresh(enrollments_edited_record)

        enrollments_edited_record = (
            enrollments_edited_record.to_dict()
            if hasattr(enrollments_edited_record, "to_dict")
            else vars(enrollments_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"enrollments_edited_record": enrollments_edited_record},
    }
    return res


async def delete_enrollments_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Enrollments)
    query = query.filter(and_(models.Enrollments.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        enrollments_deleted = record_to_delete.to_dict()
    else:
        enrollments_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"enrollments_deleted": enrollments_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """cK6DJtgeEvjhIQ9-pEM-psMkSVExEl3dWOnJXscGcwM="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_recordings_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Recordings)
    query = query.filter(and_(models.Recordings.id == id))

    recordings_one = query.first()

    recordings_one = (
        (
            recordings_one.to_dict()
            if hasattr(recordings_one, "to_dict")
            else vars(recordings_one)
        )
        if recordings_one
        else recordings_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"recordings_one": recordings_one},
    }
    return res


async def post_recordings(
    request: Request,
    db: Session,
    raw_data: schemas.PostRecordings,
):
    course_id: Union[int, float] = raw_data.course_id
    live_session_id: Union[int, float] = raw_data.live_session_id
    title: str = raw_data.title
    description: str = raw_data.description
    video_url: str = raw_data.video_url
    duration_seconds: Union[int, float] = raw_data.duration_seconds
    thumbnail_url: str = raw_data.thumbnail_url
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "title": title,
        "course_id": course_id,
        "video_url": video_url,
        "description": description,
        "created_at_dt": created_at_dt,
        "thumbnail_url": thumbnail_url,
        "live_session_id": live_session_id,
        "duration_seconds": duration_seconds,
    }
    new_recordings = models.Recordings(**record_to_be_added)
    db.add(new_recordings)
    db.commit()
    db.refresh(new_recordings)
    recordings_inserted_record = new_recordings.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"recordings_inserted_record": recordings_inserted_record},
    }
    return res


async def put_recordings_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutRecordingsId,
):
    id: str = raw_data.id
    course_id: Union[int, float] = raw_data.course_id
    live_session_id: Union[int, float] = raw_data.live_session_id
    title: str = raw_data.title
    description: str = raw_data.description
    video_url: str = raw_data.video_url
    duration_seconds: Union[int, float] = raw_data.duration_seconds
    thumbnail_url: str = raw_data.thumbnail_url
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Recordings)
    query = query.filter(and_(models.Recordings.id == id))
    recordings_edited_record = query.first()

    if recordings_edited_record:
        for key, value in {
            "id": id,
            "title": title,
            "course_id": course_id,
            "video_url": video_url,
            "description": description,
            "created_at_dt": created_at_dt,
            "thumbnail_url": thumbnail_url,
            "live_session_id": live_session_id,
            "duration_seconds": duration_seconds,
        }.items():
            setattr(recordings_edited_record, key, value)

        db.commit()

        db.refresh(recordings_edited_record)

        recordings_edited_record = (
            recordings_edited_record.to_dict()
            if hasattr(recordings_edited_record, "to_dict")
            else vars(recordings_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"recordings_edited_record": recordings_edited_record},
    }
    return res


async def delete_recordings_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Recordings)
    query = query.filter(and_(models.Recordings.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        recordings_deleted = record_to_delete.to_dict()
    else:
        recordings_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"recordings_deleted": recordings_deleted},
    }
    return res


async def get_recording_views_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.RecordingViews)
    query = query.filter(and_(models.RecordingViews.id == id))

    recording_views_one = query.first()

    recording_views_one = (
        (
            recording_views_one.to_dict()
            if hasattr(recording_views_one, "to_dict")
            else vars(recording_views_one)
        )
        if recording_views_one
        else recording_views_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"recording_views_one": recording_views_one},
    }
    return res


async def post_recording_views(
    request: Request,
    db: Session,
    raw_data: schemas.PostRecordingViews,
):
    student_id: Union[int, float] = raw_data.student_id
    recording_id: Union[int, float] = raw_data.recording_id
    watched_percent: Union[int, float] = raw_data.watched_percent
    last_watched_at_dt: str = convert_to_datetime(raw_data.last_watched_at_dt)

    record_to_be_added = {
        "student_id": student_id,
        "recording_id": recording_id,
        "watched_percent": watched_percent,
        "last_watched_at_dt": last_watched_at_dt,
    }
    new_recording_views = models.RecordingViews(**record_to_be_added)
    db.add(new_recording_views)
    db.commit()
    db.refresh(new_recording_views)
    recording_views_inserted_record = new_recording_views.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"recording_views_inserted_record": recording_views_inserted_record},
    }
    return res


async def put_recording_views_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutRecordingViewsId,
):
    id: str = raw_data.id
    student_id: Union[int, float] = raw_data.student_id
    recording_id: Union[int, float] = raw_data.recording_id
    watched_percent: Union[int, float] = raw_data.watched_percent
    last_watched_at_dt: str = convert_to_datetime(raw_data.last_watched_at_dt)

    query = db.query(models.RecordingViews)
    query = query.filter(and_(models.RecordingViews.id == id))
    recording_views_edited_record = query.first()

    if recording_views_edited_record:
        for key, value in {
            "id": id,
            "student_id": student_id,
            "recording_id": recording_id,
            "watched_percent": watched_percent,
            "last_watched_at_dt": last_watched_at_dt,
        }.items():
            setattr(recording_views_edited_record, key, value)

        db.commit()

        db.refresh(recording_views_edited_record)

        recording_views_edited_record = (
            recording_views_edited_record.to_dict()
            if hasattr(recording_views_edited_record, "to_dict")
            else vars(recording_views_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"recording_views_edited_record": recording_views_edited_record},
    }
    return res


async def delete_recording_views_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.RecordingViews)
    query = query.filter(and_(models.RecordingViews.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        recording_views_deleted = record_to_delete.to_dict()
    else:
        recording_views_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"recording_views_deleted": recording_views_deleted},
    }
    return res


async def get_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))

    profiles_one = query.first()

    profiles_one = (
        (
            profiles_one.to_dict()
            if hasattr(profiles_one, "to_dict")
            else vars(profiles_one)
        )
        if profiles_one
        else profiles_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_one": profiles_one},
    }
    return res


async def post_profiles(
    request: Request,
    db: Session,
    raw_data: schemas.PostProfiles,
):
    user_id: Union[int, float] = raw_data.user_id
    name: str = raw_data.name
    bio: str = raw_data.bio
    role: str = raw_data.role
    avatar_url: str = raw_data.avatar_url
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "bio": bio,
        "name": name,
        "role": role,
        "user_id": user_id,
        "avatar_url": avatar_url,
        "created_at_dt": created_at_dt,
    }
    new_profiles = models.Profiles(**record_to_be_added)
    db.add(new_profiles)
    db.commit()
    db.refresh(new_profiles)
    profiles_inserted_record = new_profiles.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_inserted_record": profiles_inserted_record},
    }
    return res


async def put_profiles_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutProfilesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    name: str = raw_data.name
    bio: str = raw_data.bio
    role: str = raw_data.role
    avatar_url: str = raw_data.avatar_url
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))
    profiles_edited_record = query.first()

    if profiles_edited_record:
        for key, value in {
            "id": id,
            "bio": bio,
            "name": name,
            "role": role,
            "user_id": user_id,
            "avatar_url": avatar_url,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(profiles_edited_record, key, value)

        db.commit()

        db.refresh(profiles_edited_record)

        profiles_edited_record = (
            profiles_edited_record.to_dict()
            if hasattr(profiles_edited_record, "to_dict")
            else vars(profiles_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_edited_record": profiles_edited_record},
    }
    return res


async def delete_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        profiles_deleted = record_to_delete.to_dict()
    else:
        profiles_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_deleted": profiles_deleted},
    }
    return res


async def get_courses_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Courses)
    query = query.filter(and_(models.Courses.id == id))

    courses_one = query.first()

    courses_one = (
        (
            courses_one.to_dict()
            if hasattr(courses_one, "to_dict")
            else vars(courses_one)
        )
        if courses_one
        else courses_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"courses_one": courses_one},
    }
    return res


async def post_courses(
    request: Request,
    db: Session,
    raw_data: schemas.PostCourses,
):
    instructor_id: Union[int, float] = raw_data.instructor_id
    title: str = raw_data.title
    description: str = raw_data.description
    subject: str = raw_data.subject
    thumbnail_url: str = raw_data.thumbnail_url
    is_published: Union[int, float] = raw_data.is_published
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "title": title,
        "subject": subject,
        "description": description,
        "is_published": is_published,
        "created_at_dt": created_at_dt,
        "instructor_id": instructor_id,
        "thumbnail_url": thumbnail_url,
        "updated_at_dt": updated_at_dt,
    }
    new_courses = models.Courses(**record_to_be_added)
    db.add(new_courses)
    db.commit()
    db.refresh(new_courses)
    courses_inserted_record = new_courses.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"courses_inserted_record": courses_inserted_record},
    }
    return res


async def put_courses_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutCoursesId,
):
    id: str = raw_data.id
    instructor_id: Union[int, float] = raw_data.instructor_id
    title: str = raw_data.title
    description: str = raw_data.description
    subject: str = raw_data.subject
    thumbnail_url: str = raw_data.thumbnail_url
    is_published: Union[int, float] = raw_data.is_published
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.Courses)
    query = query.filter(and_(models.Courses.id == id))
    courses_edited_record = query.first()

    if courses_edited_record:
        for key, value in {
            "id": id,
            "title": title,
            "subject": subject,
            "description": description,
            "is_published": is_published,
            "created_at_dt": created_at_dt,
            "instructor_id": instructor_id,
            "thumbnail_url": thumbnail_url,
            "updated_at_dt": updated_at_dt,
        }.items():
            setattr(courses_edited_record, key, value)

        db.commit()

        db.refresh(courses_edited_record)

        courses_edited_record = (
            courses_edited_record.to_dict()
            if hasattr(courses_edited_record, "to_dict")
            else vars(courses_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"courses_edited_record": courses_edited_record},
    }
    return res


async def delete_courses_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Courses)
    query = query.filter(and_(models.Courses.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        courses_deleted = record_to_delete.to_dict()
    else:
        courses_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"courses_deleted": courses_deleted},
    }
    return res


async def get_study_materials_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.StudyMaterials)
    query = query.filter(and_(models.StudyMaterials.id == id))

    study_materials_one = query.first()

    study_materials_one = (
        (
            study_materials_one.to_dict()
            if hasattr(study_materials_one, "to_dict")
            else vars(study_materials_one)
        )
        if study_materials_one
        else study_materials_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"study_materials_one": study_materials_one},
    }
    return res


async def post_study_materials(
    request: Request,
    db: Session,
    raw_data: schemas.PostStudyMaterials,
):
    course_id: Union[int, float] = raw_data.course_id
    title: str = raw_data.title
    description: str = raw_data.description
    file_url: str = raw_data.file_url
    file_type: str = raw_data.file_type
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "title": title,
        "file_url": file_url,
        "course_id": course_id,
        "file_type": file_type,
        "description": description,
        "created_at_dt": created_at_dt,
    }
    new_study_materials = models.StudyMaterials(**record_to_be_added)
    db.add(new_study_materials)
    db.commit()
    db.refresh(new_study_materials)
    study_materials_inserted_record = new_study_materials.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"study_materials_inserted_record": study_materials_inserted_record},
    }
    return res


async def put_study_materials_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutStudyMaterialsId,
):
    id: str = raw_data.id
    course_id: Union[int, float] = raw_data.course_id
    title: str = raw_data.title
    description: str = raw_data.description
    file_url: str = raw_data.file_url
    file_type: str = raw_data.file_type
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.StudyMaterials)
    query = query.filter(and_(models.StudyMaterials.id == id))
    study_materials_edited_record = query.first()

    if study_materials_edited_record:
        for key, value in {
            "id": id,
            "title": title,
            "file_url": file_url,
            "course_id": course_id,
            "file_type": file_type,
            "description": description,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(study_materials_edited_record, key, value)

        db.commit()

        db.refresh(study_materials_edited_record)

        study_materials_edited_record = (
            study_materials_edited_record.to_dict()
            if hasattr(study_materials_edited_record, "to_dict")
            else vars(study_materials_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"study_materials_edited_record": study_materials_edited_record},
    }
    return res


async def delete_study_materials_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.StudyMaterials)
    query = query.filter(and_(models.StudyMaterials.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        study_materials_deleted = record_to_delete.to_dict()
    else:
        study_materials_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"study_materials_deleted": study_materials_deleted},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def get_live_sessions_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.LiveSessions)
    query = query.filter(and_(models.LiveSessions.id == id))

    live_sessions_one = query.first()

    live_sessions_one = (
        (
            live_sessions_one.to_dict()
            if hasattr(live_sessions_one, "to_dict")
            else vars(live_sessions_one)
        )
        if live_sessions_one
        else live_sessions_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"live_sessions_one": live_sessions_one},
    }
    return res


async def post_live_sessions(
    request: Request,
    db: Session,
    raw_data: schemas.PostLiveSessions,
):
    course_id: Union[int, float] = raw_data.course_id
    title: str = raw_data.title
    description: str = raw_data.description
    scheduled_at_dt: str = convert_to_datetime(raw_data.scheduled_at_dt)
    duration_minutes: Union[int, float] = raw_data.duration_minutes
    join_url: str = raw_data.join_url
    status: str = raw_data.status
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "title": title,
        "status": status,
        "join_url": join_url,
        "course_id": course_id,
        "description": description,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "scheduled_at_dt": scheduled_at_dt,
        "duration_minutes": duration_minutes,
    }
    new_live_sessions = models.LiveSessions(**record_to_be_added)
    db.add(new_live_sessions)
    db.commit()
    db.refresh(new_live_sessions)
    live_sessions_inserted_record = new_live_sessions.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"live_sessions_inserted_record": live_sessions_inserted_record},
    }
    return res


async def put_live_sessions_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutLiveSessionsId,
):
    id: str = raw_data.id
    course_id: Union[int, float] = raw_data.course_id
    title: str = raw_data.title
    description: str = raw_data.description
    scheduled_at_dt: str = convert_to_datetime(raw_data.scheduled_at_dt)
    duration_minutes: Union[int, float] = raw_data.duration_minutes
    join_url: str = raw_data.join_url
    status: str = raw_data.status
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.LiveSessions)
    query = query.filter(and_(models.LiveSessions.id == id))
    live_sessions_edited_record = query.first()

    if live_sessions_edited_record:
        for key, value in {
            "id": id,
            "title": title,
            "status": status,
            "join_url": join_url,
            "course_id": course_id,
            "description": description,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "scheduled_at_dt": scheduled_at_dt,
            "duration_minutes": duration_minutes,
        }.items():
            setattr(live_sessions_edited_record, key, value)

        db.commit()

        db.refresh(live_sessions_edited_record)

        live_sessions_edited_record = (
            live_sessions_edited_record.to_dict()
            if hasattr(live_sessions_edited_record, "to_dict")
            else vars(live_sessions_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"live_sessions_edited_record": live_sessions_edited_record},
    }
    return res


async def delete_live_sessions_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.LiveSessions)
    query = query.filter(and_(models.LiveSessions.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        live_sessions_deleted = record_to_delete.to_dict()
    else:
        live_sessions_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"live_sessions_deleted": live_sessions_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """cK6DJtgeEvjhIQ9-pEM-psMkSVExEl3dWOnJXscGcwM="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def delete_course_progress_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.CourseProgress)
    query = query.filter(and_(models.CourseProgress.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        course_progress_deleted = record_to_delete.to_dict()
    else:
        course_progress_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"course_progress_deleted": course_progress_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJpYW11c2VmcmVlQGdtYWlsLmNvbSIsICJ1c2VyX2lkIjogImUwMjdkMzlkZmU2NTQ2NWU4OTdhMmI0NjY1OGY5ZTdlIiwgIm9yZ19pZCI6ICJOQSIsICJzdGF0ZSI6ICJzaWdudXAiLCAicm9sZV9uYW1lIjogIk5BIiwgInJvbGVfaWQiOiAiTkEiLCAicGxhbl9pZCI6ICIxMDEiLCAiYWNjb3VudF92ZXJpZmllZCI6ICIxIiwgImFjY291bnRfc3RhdHVzIjogIjAiLCAidXNlcl9uYW1lIjogIlVOS05PV04iLCAic2lnbnVwX3F1ZXN0aW9uIjogMywgInRva2VuX2xpbWl0IjogbnVsbCwgInRva2VuX3R5cGUiOiAiYWNjZXNzIiwgImV4cCI6IDE3ODI4ODY0OTUsICJleHBpcnlfdGltZSI6IDE3ODI4ODY0OTV9LoXP_ISJS3i5c0DjLFfysaYR6PzRyR3iSpVRigFVNBGuec943c46GU8fpY7B959xK0Jw_uqspIJFfGVg0FXiCg",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_fc872c4c981c4c689cbe464064570518",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_notifications(
    request: Request,
    db: Session,
    raw_data: schemas.PostNotifications,
):
    user_id: Union[int, float] = raw_data.user_id
    message: str = raw_data.message
    is_read: Union[int, float] = raw_data.is_read
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "is_read": is_read,
        "message": message,
        "user_id": user_id,
        "created_at_dt": created_at_dt,
    }
    new_notifications = models.Notifications(**record_to_be_added)
    db.add(new_notifications)
    db.commit()
    db.refresh(new_notifications)
    notifications_inserted_record = new_notifications.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_inserted_record": notifications_inserted_record},
    }
    return res


async def put_notifications_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutNotificationsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    message: str = raw_data.message
    is_read: Union[int, float] = raw_data.is_read
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Notifications)
    query = query.filter(and_(models.Notifications.id == id))
    notifications_edited_record = query.first()

    if notifications_edited_record:
        for key, value in {
            "id": id,
            "is_read": is_read,
            "message": message,
            "user_id": user_id,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(notifications_edited_record, key, value)

        db.commit()

        db.refresh(notifications_edited_record)

        notifications_edited_record = (
            notifications_edited_record.to_dict()
            if hasattr(notifications_edited_record, "to_dict")
            else vars(notifications_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_edited_record": notifications_edited_record},
    }
    return res


async def delete_notifications_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Notifications)
    query = query.filter(and_(models.Notifications.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        notifications_deleted = record_to_delete.to_dict()
    else:
        notifications_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_deleted": notifications_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """cK6DJtgeEvjhIQ9-pEM-psMkSVExEl3dWOnJXscGcwM=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
