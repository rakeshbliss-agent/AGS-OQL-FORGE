"""
Pydantic models and SQLAlchemy ORM schemas for OQL Forge
"""

from sqlalchemy import Column, Integer, String, Text, Boolean, Float, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import create_engine
from pydantic import BaseModel
from typing import List, Optional, Dict, Any, Literal
from enum import Enum

Base = declarative_base()

# SQLAlchemy Models
class Persona(Base):
    __tablename__ = "personas"
    
    id = Column(Integer, primary_key=True)
    division = Column(String, nullable=False)
    it_or_business = Column(String, nullable=False)  # "IT" or "Business"
    value_chain = Column(String, nullable=False)
    persona_type = Column(String, nullable=False)
    role_id = Column(String, nullable=False)
    role_name = Column(String, nullable=False)

class Offer(Base):
    __tablename__ = "offers"
    
    offer_id = Column(String, primary_key=True)
    value_chain = Column(String, nullable=False)
    practice = Column(String, nullable=False)
    offer_name = Column(String, nullable=False)
    definition = Column(Text, nullable=False)
    target_roles_pipe = Column(String, nullable=False)  # pipe-delimited role_ids
    it_or_business = Column(String, nullable=False)

class Playbook(Base):
    __tablename__ = "playbooks"
    
    id = Column(Integer, primary_key=True)
    offer_id = Column(String, nullable=False)
    pains_pipe = Column(String, nullable=True)
    outcomes_pipe = Column(String, nullable=True)
    buying_triggers_pipe = Column(String, nullable=True)
    discovery_qs_pipe = Column(String, nullable=True)
    risks_pipe = Column(String, nullable=True)
    counters_pipe = Column(String, nullable=True)
    plan_build_run = Column(String, nullable=True)

class Evidence(Base):
    __tablename__ = "evidence"
    
    evidence_id = Column(String, primary_key=True)
    offer_id = Column(String, nullable=False)
    type = Column(String, nullable=False)  # "case", "solution", "lab", "pov"
    ref = Column(String, nullable=False)  # case_id or doc path
    title = Column(String, nullable=False)
    client_safe = Column(Boolean, nullable=False)

class CaseAbstract(Base):
    __tablename__ = "case_abstracts"
    
    case_id = Column(String, primary_key=True)
    title_safe = Column(String, nullable=False)
    abstract_safe = Column(Text, nullable=False)
    tags_pipe = Column(String, nullable=True)

# Pydantic Models
class SelectionInput(BaseModel):
    division: str
    value_chain: str
    persona_type: str
    role_id: str

class Source(BaseModel):
    type: Literal["solution", "case", "lab", "pov"]
    ref: str

class OQLRow(BaseModel):
    offer_id: str
    offer_name: str
    pain: str
    ags_solve: str
    plan_build_run: str
    expected_outcomes: List[str]
    buying_triggers: List[str]
    discovery_questions: List[str]
    risks_counters: List[str]
    sources: List[Source]
    evidence_score: float
    # Keep legacy fields for backward compatibility
    risks: List[str]
    counters: List[str]

class SelectionOutput(BaseModel):
    division: str
    value_chain: str
    persona_type: str
    role_id: str

class AuditLog(BaseModel):
    sources_used: List[str]
    timestamp: str

class GenerateResponse(BaseModel):
    selection: SelectionOutput
    oql: List[OQLRow]
    audit: AuditLog

# Configuration
DATABASE_URL = "sqlite:///./oql_forge.db"
