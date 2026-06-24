from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class CourseProgress(BaseModel):
    enrollment_id: int
    progress_percent: Optional[Union[int, float]]=None
    last_accessed_at_dt: Optional[Any]=None


class ReadCourseProgress(BaseModel):
    enrollment_id: int
    progress_percent: Optional[Union[int, float]]=None
    last_accessed_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Courses(BaseModel):
    instructor_id: int
    title: str
    description: Optional[str]=None
    subject: Optional[str]=None
    thumbnail_url: Optional[str]=None
    is_published: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadCourses(BaseModel):
    instructor_id: int
    title: str
    description: Optional[str]=None
    subject: Optional[str]=None
    thumbnail_url: Optional[str]=None
    is_published: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Enrollments(BaseModel):
    student_id: int
    course_id: int
    enrolled_at_dt: Optional[Any]=None
    status: Optional[str]=None


class ReadEnrollments(BaseModel):
    student_id: int
    course_id: int
    enrolled_at_dt: Optional[Any]=None
    status: Optional[str]=None
    class Config:
        from_attributes = True


class LiveSessions(BaseModel):
    course_id: int
    title: str
    description: Optional[str]=None
    scheduled_at_dt: Any
    duration_minutes: Optional[Union[int, float]]=None
    join_url: Optional[str]=None
    status: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadLiveSessions(BaseModel):
    course_id: int
    title: str
    description: Optional[str]=None
    scheduled_at_dt: Any
    duration_minutes: Optional[Union[int, float]]=None
    join_url: Optional[str]=None
    status: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Notifications(BaseModel):
    user_id: int
    message: str
    is_read: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadNotifications(BaseModel):
    user_id: int
    message: str
    is_read: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Profiles(BaseModel):
    user_id: int
    name: str
    bio: Optional[str]=None
    role: str
    avatar_url: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadProfiles(BaseModel):
    user_id: int
    name: str
    bio: Optional[str]=None
    role: str
    avatar_url: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class RecordingViews(BaseModel):
    student_id: int
    recording_id: int
    watched_percent: Optional[Union[int, float]]=None
    last_watched_at_dt: Optional[Any]=None


class ReadRecordingViews(BaseModel):
    student_id: int
    recording_id: int
    watched_percent: Optional[Union[int, float]]=None
    last_watched_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Recordings(BaseModel):
    course_id: int
    live_session_id: Optional[Union[int, float]]=None
    title: str
    description: Optional[str]=None
    video_url: str
    duration_seconds: Optional[Union[int, float]]=None
    thumbnail_url: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadRecordings(BaseModel):
    course_id: int
    live_session_id: Optional[Union[int, float]]=None
    title: str
    description: Optional[str]=None
    video_url: str
    duration_seconds: Optional[Union[int, float]]=None
    thumbnail_url: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class SessionAttendance(BaseModel):
    student_id: int
    live_session_id: int
    attended_at_dt: Optional[Any]=None


class ReadSessionAttendance(BaseModel):
    student_id: int
    live_session_id: int
    attended_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class StudyMaterials(BaseModel):
    course_id: int
    title: str
    description: Optional[str]=None
    file_url: str
    file_type: str
    created_at_dt: Optional[Any]=None


class ReadStudyMaterials(BaseModel):
    course_id: int
    title: str
    description: Optional[str]=None
    file_url: str
    file_type: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostSessionAttendance(BaseModel):
    student_id: Union[int, float] = Field(...)
    live_session_id: Union[int, float] = Field(...)
    attended_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutSessionAttendanceId(BaseModel):
    id: str = Field(..., max_length=100)
    student_id: Union[int, float] = Field(...)
    live_session_id: Union[int, float] = Field(...)
    attended_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostCourseProgress(BaseModel):
    enrollment_id: Union[int, float] = Field(...)
    progress_percent: Optional[Union[int, float]]=None
    last_accessed_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutCourseProgressId(BaseModel):
    id: str = Field(..., max_length=100)
    enrollment_id: Union[int, float] = Field(...)
    progress_percent: Optional[Union[int, float]]=None
    last_accessed_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostEnrollments(BaseModel):
    student_id: Union[int, float] = Field(...)
    course_id: Union[int, float] = Field(...)
    enrolled_at_dt: Optional[str]=None
    status: Optional[str]=None

    class Config:
        from_attributes = True



class PutEnrollmentsId(BaseModel):
    id: str = Field(..., max_length=100)
    student_id: Union[int, float] = Field(...)
    course_id: Union[int, float] = Field(...)
    enrolled_at_dt: Optional[str]=None
    status: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostRecordings(BaseModel):
    course_id: int = Field(...)
    live_session_id: Optional[int]=None
    title: str = Field(..., max_length=255)
    description: Optional[str]=None
    video_url: str = Field(..., max_length=255)
    duration_seconds: Optional[int]=None
    thumbnail_url: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutRecordingsId(BaseModel):
    id: str = Field(..., max_length=100)
    course_id: Union[int, float] = Field(...)
    live_session_id: Optional[Union[int, float]]=None
    title: str = Field(..., max_length=255)
    description: Optional[str]=None
    video_url: str = Field(..., max_length=255)
    duration_seconds: Optional[Union[int, float]]=None
    thumbnail_url: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostRecordingViews(BaseModel):
    student_id: Union[int, float] = Field(...)
    recording_id: Union[int, float] = Field(...)
    watched_percent: Optional[Union[int, float]]=None
    last_watched_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutRecordingViewsId(BaseModel):
    id: str = Field(..., max_length=100)
    student_id: Union[int, float] = Field(...)
    recording_id: Union[int, float] = Field(...)
    watched_percent: Optional[Union[int, float]]=None
    last_watched_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostProfiles(BaseModel):
    user_id: Union[int, float] = Field(...)
    name: str = Field(..., max_length=100)
    bio: Optional[str]=None
    role: str = Field(..., max_length=50)
    avatar_url: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutProfilesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    name: str = Field(..., max_length=100)
    bio: Optional[str]=None
    role: str = Field(..., max_length=50)
    avatar_url: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostCourses(BaseModel):
    instructor_id: Union[int, float] = Field(...)
    title: str = Field(..., max_length=255)
    description: Optional[str]=None
    subject: Optional[str]=None
    thumbnail_url: Optional[str]=None
    is_published: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutCoursesId(BaseModel):
    id: str = Field(..., max_length=100)
    instructor_id: Union[int, float] = Field(...)
    title: str = Field(..., max_length=255)
    description: Optional[str]=None
    subject: Optional[str]=None
    thumbnail_url: Optional[str]=None
    is_published: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostStudyMaterials(BaseModel):
    course_id: Union[int, float] = Field(...)
    title: str = Field(..., max_length=255)
    description: Optional[str]=None
    file_url: str = Field(..., max_length=255)
    file_type: str = Field(..., max_length=50)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutStudyMaterialsId(BaseModel):
    id: str = Field(..., max_length=100)
    course_id: Union[int, float] = Field(...)
    title: str = Field(..., max_length=255)
    description: Optional[str]=None
    file_url: str = Field(..., max_length=255)
    file_type: str = Field(..., max_length=50)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostLiveSessions(BaseModel):
    course_id: Union[int, float] = Field(...)
    title: str = Field(..., max_length=255)
    description: Optional[str]=None
    scheduled_at_dt: str = Field(..., max_length=100)
    duration_minutes: Optional[Union[int, float]]=None
    join_url: Optional[str]=None
    status: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutLiveSessionsId(BaseModel):
    id: str = Field(..., max_length=100)
    course_id: Union[int, float] = Field(...)
    title: str = Field(..., max_length=255)
    description: Optional[str]=None
    scheduled_at_dt: str = Field(..., max_length=100)
    duration_minutes: Optional[Union[int, float]]=None
    join_url: Optional[str]=None
    status: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostNotifications(BaseModel):
    user_id: Union[int, float] = Field(...)
    message: str = Field(..., max_length=100)
    is_read: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutNotificationsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    message: str = Field(..., max_length=100)
    is_read: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetSessionAttendanceIdQueryParams(BaseModel):
    """Query parameter validation for get_session_attendance_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteSessionAttendanceIdQueryParams(BaseModel):
    """Query parameter validation for delete_session_attendance_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetCourseProgressIdQueryParams(BaseModel):
    """Query parameter validation for get_course_progress_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetNotificationsIdQueryParams(BaseModel):
    """Query parameter validation for get_notifications_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetEnrollmentsIdQueryParams(BaseModel):
    """Query parameter validation for get_enrollments_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteEnrollmentsIdQueryParams(BaseModel):
    """Query parameter validation for delete_enrollments_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetRecordingsIdQueryParams(BaseModel):
    """Query parameter validation for get_recordings_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteRecordingsIdQueryParams(BaseModel):
    """Query parameter validation for delete_recordings_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetRecordingViewsIdQueryParams(BaseModel):
    """Query parameter validation for get_recording_views_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteRecordingViewsIdQueryParams(BaseModel):
    """Query parameter validation for delete_recording_views_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetProfilesIdQueryParams(BaseModel):
    """Query parameter validation for get_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteProfilesIdQueryParams(BaseModel):
    """Query parameter validation for delete_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetCoursesIdQueryParams(BaseModel):
    """Query parameter validation for get_courses_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteCoursesIdQueryParams(BaseModel):
    """Query parameter validation for delete_courses_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetStudyMaterialsIdQueryParams(BaseModel):
    """Query parameter validation for get_study_materials_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteStudyMaterialsIdQueryParams(BaseModel):
    """Query parameter validation for delete_study_materials_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetLiveSessionsIdQueryParams(BaseModel):
    """Query parameter validation for get_live_sessions_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteLiveSessionsIdQueryParams(BaseModel):
    """Query parameter validation for delete_live_sessions_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteCourseProgressIdQueryParams(BaseModel):
    """Query parameter validation for delete_course_progress_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteNotificationsIdQueryParams(BaseModel):
    """Query parameter validation for delete_notifications_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
