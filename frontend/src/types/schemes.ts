export type MatchStatus = "MATCHED" | "PARTIAL" | "NOT_MATCHED" | "VERIFICATION_REQUIRED";
export type VerificationStatus = "verified" | "verification_required";
export type SchemeScope = "central" | "state";
export type DocumentCategory = "documented_mandatory" | "bank_variable" | "general_preparation";

export interface SchemeDocumentItem {
  name_en: string;
  name_kn: string;
  requirement_category: DocumentCategory;
}

export interface SchemeEvaluation {
  scheme_id: string;
  name_en: string;
  name_kn: string;
  scope: SchemeScope;
  authority_en: string;
  authority_kn: string;
  issuing_authority: string;
  source_title: string;
  source_publication_date?: string | null;
  description_en: string;
  description_kn: string;
  official_url: string;
  source_document_url: string;
  last_verified_date: string;
  verification_status: VerificationStatus;
  status: MatchStatus;
  reason_en: string;
  reason_kn: string;
  matched_conditions: string[];
  contextual_farm_notes: string[];
  missing_information: string[];
  required_documents: SchemeDocumentItem[];
  verification_instructions_en: string;
  verification_instructions_kn: string;
  disclaimer_en: string;
  disclaimer_kn: string;
}

export interface KccGuideOut {
  scheme_id: string;
  title_en: string;
  title_kn: string;
  authority_en: string;
  authority_kn: string;
  issuing_authority: string;
  source_title: string;
  source_publication_date?: string | null;
  official_url: string;
  source_document_url: string;
  last_verified_date: string;
  is_source_verified: boolean;
  verification_warning_en?: string | null;
  verification_warning_kn?: string | null;
  required_documents: SchemeDocumentItem[];
  guidance_notes_en: string[];
  guidance_notes_kn: string[];
  disclaimer_en: string;
  disclaimer_kn: string;
}

export interface FarmSchemesEvaluationResult {
  farm_id?: number | null;
  farm_name?: string | null;
  evaluated_at_utc: string;
  schemes: SchemeEvaluation[];
  kcc_guide: KccGuideOut;
  data_minimization_note_en: string;
  data_minimization_note_kn: string;
  global_disclaimer_en: string;
  global_disclaimer_kn: string;
}
