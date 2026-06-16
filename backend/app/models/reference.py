from sqlalchemy import Column, String, Integer
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid
from app.database import Base


class ConfidentialityLevel(Base):
    __tablename__ = "confidentiality_levels"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code = Column(String(20), unique=True, nullable=False)
    label = Column(String(100), nullable=False)
    min_clearance = Column(Integer, nullable=False)


class CopyrightStatus(Base):
    __tablename__ = "copyright_statuses"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code = Column(String(30), unique=True, nullable=False)
    label = Column(String(100), nullable=False)
    restrictions = Column(JSONB, default={})
