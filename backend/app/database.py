import logging
from datetime import datetime, timezone

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    String,
    Text,
    create_engine,
    text,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
    sessionmaker,
)

from .config import settings

SQLALCHEMY_DATABASE_URL = settings.DATABASE_URL

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Base class for SQLAlchemy models."""

    pass


class DBCourse(Base):
    """Database model for a course."""

    __tablename__ = "courses"

    id: Mapped[str] = mapped_column(String, primary_key=True, index=True)
    search_id: Mapped[str] = mapped_column(String, index=True)  # Normalized ID for fast lookup
    title: Mapped[str] = mapped_column(String, index=True)
    description: Mapped[str] = mapped_column(Text)
    credits: Mapped[float] = mapped_column(Float)
    prerequisites: Mapped[str | None] = mapped_column(Text, nullable=True)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(384), nullable=True)  # type: ignore

    sections = relationship("DBSection", back_populates="course", cascade="all, delete-orphan")
    favorited_by = relationship("DBUserFavorite", back_populates="course")


class DBSection(Base):
    """Database model for a course section."""

    __tablename__ = "sections"

    id: Mapped[str] = mapped_column(String, primary_key=True, index=True)
    course_id: Mapped[str] = mapped_column(String, ForeignKey("courses.id"))
    section_code: Mapped[str] = mapped_column(String)
    semester: Mapped[str] = mapped_column(String, index=True)
    timing: Mapped[str | None] = mapped_column(String, nullable=True)
    instructor: Mapped[str | None] = mapped_column(String, nullable=True)
    location: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[str | None] = mapped_column(String, nullable=True)
    type: Mapped[str | None] = mapped_column(String, nullable=True)

    course = relationship("DBCourse", back_populates="sections")


class DBUser(Base):
    """Database model for a user."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )

    favorites = relationship("DBUserFavorite", back_populates="user")


class DBUserFavorite(Base):
    """Database model for a user's favorite course."""

    __tablename__ = "user_favorites"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    course_id: Mapped[str] = mapped_column(ForeignKey("courses.id"), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )

    user = relationship("DBUser", back_populates="favorites")
    course = relationship("DBCourse", back_populates="favorited_by")


class DBUserOTP(Base):
    """Database model for a user's OTP."""

    __tablename__ = "user_otps"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String, index=True)
    otp_hash: Mapped[str] = mapped_column(String)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )


class DBInstructor(Base):
    """Database model for an instructor."""

    __tablename__ = "instructors"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String, unique=True, index=True)
    email: Mapped[str | None] = mapped_column(String, nullable=True)
    photo_url: Mapped[str | None] = mapped_column(String, nullable=True)
    photo_local_path: Mapped[str | None] = mapped_column(String, nullable=True)
    department: Mapped[str] = mapped_column(String, default="Computer Science and Engineering")
    title: Mapped[str | None] = mapped_column(String, nullable=True)
    research_interests: Mapped[str | None] = mapped_column(Text, nullable=True)
    profile_url: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relationships
    course_sections = relationship("DBCourseInstructor", back_populates="instructor")


class DBCourseInstructor(Base):
    """Junction table linking courses to instructors via sections."""

    __tablename__ = "course_instructors"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    course_id: Mapped[str] = mapped_column(String, ForeignKey("courses.id"), index=True)
    instructor_id: Mapped[int] = mapped_column(ForeignKey("instructors.id"), index=True)
    semester: Mapped[str] = mapped_column(String, index=True)
    section_code: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    course = relationship("DBCourse")
    instructor = relationship("DBInstructor", back_populates="course_sections")


def init_db():
    """Initialize the database and create tables."""
    # Only attempt to create the extension if we are using PostgreSQL
    if engine.dialect.name == "postgresql":
        try:
            with engine.connect() as connection:
                connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                connection.commit()
                connection.execute(
                    text(
                        "CREATE INDEX IF NOT EXISTS idx_courses_embedding "
                        "ON courses USING hnsw (embedding vector_cosine_ops)"
                    )
                )
                connection.commit()
        except Exception as e:
            logger = logging.getLogger(__name__)
            logger.warning(f"Could not enable pgvector extension: {e}")

    Base.metadata.create_all(bind=engine)


def get_db():
    """Dependency to get a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
