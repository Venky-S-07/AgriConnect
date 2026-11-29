"""Pydantic v2 schemas for Milestone 6 Phase 1 Government Schemes & KCC Guide."""

from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict


MatchStatus = Literal["MATCHED", "PARTIAL", "NOT_MATCHED", "VERIFICATION_REQUIRED"]
VerificationStatus = Literal["verified", "verification_required"]
SchemeScope = Literal["central", "state"]
DocumentCategory = Literal["documented_mandatory", "bank_variable", "general_preparation"]


class SchemeDocumentItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    name_en: str
    name_kn: str
    requirement_category: DocumentCategory = "general_preparation"


class SchemeEvaluation(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    scheme_id: str
    name_en: str
    name_kn: str
    scope: SchemeScope
    authority_en: str
    authority_kn: str
    issuing_authority: str
    source_title: str
    source_publication_date: Optional[str] = None
    description_en: str
    description_kn: str
    official_url: str
    source_document_url: str
    last_verified_date: str
    verification_status: VerificationStatus
    status: MatchStatus
    reason_en: str
    reason_kn: str
    matched_conditions: List[str] = []
    contextual_farm_notes: List[str] = []
    missing_information: List[str] = []
    required_documents: List[SchemeDocumentItem] = []
    verification_instructions_en: str
    verification_instructions_kn: str
    disclaimer_en: str
    disclaimer_kn: str


class KccGuideOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    scheme_id: str = "kcc"
    title_en: str
    title_kn: str
    authority_en: str
    authority_kn: str
    issuing_authority: str
    source_title: str
    source_publication_date: Optional[str] = None
    official_url: str
    source_document_url: str
    last_verified_date: str
    is_source_verified: bool
    verification_warning_en: Optional[str] = None
    verification_warning_kn: Optional[str] = None
    required_documents: List[SchemeDocumentItem]
    guidance_notes_en: List[str]
    guidance_notes_kn: List[str]
    disclaimer_en: str
    disclaimer_kn: str


class FarmSchemesEvaluationResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    farm_id: Optional[int] = None
    farm_name: Optional[str] = None
    evaluated_at_utc: str
    schemes: List[SchemeEvaluation]
    kcc_guide: KccGuideOut
    data_minimization_note_en: str
    data_minimization_note_kn: str
    global_disclaimer_en: str
    global_disclaimer_kn: str
