from pydantic import BaseModel, ConfigDict


class Section(BaseModel):
    """Schema for a course section."""

    model_config = ConfigDict(from_attributes=True)

    section_code: str
    semester: str
    timing: str | None = None
    instructor: str | None = None
    location: str | None = None
    status: str | None = None
    type: str | None = None


class Course(BaseModel):
    """Schema for a course."""

    model_config = ConfigDict(from_attributes=True)

    id: str  # e.g., CSCI-UA 473
    title: str
    description: str
    credits: float
    sections: list[Section] = []
    prerequisites: str | None = None


class User(BaseModel):
    """Schema for a user."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    is_active: bool


class OTPRequest(BaseModel):
    """Schema for OTP request."""

    email: str


class OTPVerify(BaseModel):
    """Schema for OTP verification."""

    email: str
    otp: str


class Token(BaseModel):
    """Schema for authentication token."""

    access_token: str
    token_type: str


class FavoriteResponse(BaseModel):
    """Schema for favorite toggle response."""

    course_id: str
    status: str


class InstructorResponse(BaseModel):
    """Schema for instructor information."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    title: str | None = None
    photo_url: str | None = None
    profile_url: str | None = None
    research_interests: str | None = None


class SectionWithInstructor(BaseModel):
    """Schema for a course section with instructor details."""

    model_config = ConfigDict(from_attributes=True)

    section_code: str
    semester: str
    timing: str | None = None
    instructor: str | None = None
    instructor_details: InstructorResponse | None = None
    location: str | None = None
    status: str | None = None
    type: str | None = None
