from sqlalchemy import Column, String, Integer, BigInteger, Text, ForeignKey, CheckConstraint, func, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY, TSVECTOR
from sqlalchemy.orm import relationship
import uuid
from app.database import Base


class Document(Base):
    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(300), nullable=False)
    description = Column(Text)
    file_path = Column(String(512), nullable=False)
    file_size = Column(BigInteger, nullable=False)
    checksum_sha256 = Column(String(64), nullable=False)
    mime_type = Column(String(100))
    conf_level_id = Column(UUID(as_uuid=True), ForeignKey("confidentiality_levels.id"), nullable=False)
    copyright_id = Column(UUID(as_uuid=True), ForeignKey("copyright_statuses.id"), nullable=False)
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    status = Column(String(20), nullable=False)
    version = Column(Integer, default=1)
    fts_search = Column(TSVECTOR)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), onupdate=func.now())

    __table_args__ = (
        CheckConstraint("status IN ('draft', 'pending', 'published', 'rejected', 'archived')"),
    )

    owner = relationship("User", back_populates="documents")
    conf_level = relationship("ConfidentialityLevel")
    copyright = relationship("CopyrightStatus")
    ml_meta = relationship(
        "DocMLMeta", back_populates="document", uselist=False,
        cascade="all, delete-orphan", passive_deletes=True,
    )
    categories = relationship("Category", secondary="doc_category")
    access_requests = relationship(
        "AccessRequest", back_populates="document",
        cascade="all, delete-orphan", passive_deletes=True,
    )
    access_grants = relationship(
        "DocumentAccess", back_populates="document",
        cascade="all, delete-orphan", passive_deletes=True,
    )


class DocMLMeta(Base):
    __tablename__ = "doc_ml_meta"

    doc_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), primary_key=True)
    author = Column(String(200))
    year = Column(Integer)
    discipline = Column(String(200))
    keywords = Column(ARRAY(Text))
    confidence_scores = Column(JSONB, default={})
    model_version = Column(String(20), nullable=False)

    document = relationship("Document", back_populates="ml_meta")


class Category(Base):
    __tablename__ = "categories"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(200), nullable=False)
    description = Column(Text)


class DocCategory(Base):
    __tablename__ = "doc_category"

    doc_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), primary_key=True)
    category_id = Column(UUID(as_uuid=True), ForeignKey("categories.id", ondelete="CASCADE"), primary_key=True)
