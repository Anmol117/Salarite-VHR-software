from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Text,
    VARCHAR,
)
from sqlalchemy.orm import relationship

from database import Base


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(VARCHAR, nullable=False)
    email = Column(VARCHAR, nullable=False, unique=True)
    password = Column(VARCHAR, nullable=False)
    role = Column(VARCHAR, nullable=False)  # 'employer' or 'hr'

    # Relationships
    tasks_assigned_by = relationship(
        "Task", foreign_keys="Task.assigned_by", back_populates="assigner"
    )
    tasks_assigned_to = relationship(
        "Task", foreign_keys="Task.assigned_to", back_populates="assignee"
    )
    interviews_created = relationship("Interview", back_populates="creator")


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(VARCHAR, nullable=False)
    description = Column(Text, nullable=True)
    assigned_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=False)
    status = Column(VARCHAR, nullable=False, default="pending")
    progress_note = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    # Relationships
    assigner = relationship("User", foreign_keys=[assigned_by], back_populates="tasks_assigned_by")
    assignee = relationship("User", foreign_keys=[assigned_to], back_populates="tasks_assigned_to")
    interviews = relationship("Interview", back_populates="task")


class Interview(Base):
    __tablename__ = "interviews"

    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(Integer, ForeignKey("tasks.id"), nullable=True)
    candidate_name = Column(VARCHAR, nullable=False)
    candidate_email = Column(VARCHAR, nullable=False)
    mode = Column(VARCHAR, nullable=False)  # 'voice', 'video', 'chat'
    scheduled_at = Column(DateTime, nullable=False)
    status = Column(VARCHAR, nullable=False, default="scheduled")
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Relationships
    task = relationship("Task", back_populates="interviews")
    creator = relationship("User", back_populates="interviews_created")
