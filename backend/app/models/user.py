from sqlalchemy import Column, String, Boolean, ForeignKey, Integer, func, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from app.database import Base


class Role(Base):
    __tablename__ = "roles"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(50), unique=True, nullable=False)
    clearance_level = Column(Integer, default=0)

    users = relationship("User", back_populates="role")


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(64), unique=True, nullable=False)
    full_name = Column(String(200))
    password_hash = Column(String(128), nullable=False)
    role_id = Column(UUID(as_uuid=True), ForeignKey("roles.id"), nullable=False)
    department = Column(String(100))
    group_id = Column(UUID(as_uuid=True), ForeignKey("groups.id"))
    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())

    role = relationship("Role", back_populates="users")
    group = relationship("Group", back_populates="students", foreign_keys=[group_id])
    led_groups = relationship("Group", back_populates="teacher", foreign_keys="Group.teacher_id")
    documents = relationship("Document", back_populates="owner")
    audit_logs = relationship("AuditLog", back_populates="user")
    access_requests = relationship("AccessRequest", back_populates="user")
