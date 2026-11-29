import React from 'react';
import {
  FarmSchemesEvaluationResult,
  MatchStatus,
  SchemeDocumentItem,
} from '../types/schemes';
import { AgriCard } from './AgriCard';
import { AgriBadge } from './AgriBadge';
import { Landmark, ExternalLink, AlertTriangle, ShieldCheck, FileText, Info } from 'lucide-react';

interface SchemesCardProps {
  data: FarmSchemesEvaluationResult | null;
  loading: boolean;
  error: string | null;
  lang: string;
  t: (key: string) => string;
}

export const SchemesCard: React.FC<SchemesCardProps> = ({
  data,
  loading,
  error,
  lang,
  t,
}) => {
  const isKn = lang === 'kn';

  if (loading) {
    return (
      <AgriCard className="p-5 sm:p-6 animate-pulse">
        <div className="flex items-center space-x-3 mb-4">
          <Landmark className="w-5 h-5 text-agri-700" />
          <h2 className="text-base sm:text-lg font-bold text-slate-900">{t('schemes_title')}</h2>
        </div>
        <div className="space-y-3 mb-3">
          <div className="h-24 bg-slate-100 rounded-xl" />
          <div className="h-24 bg-slate-100 rounded-xl" />
        </div>
        <p className="text-slate-500 text-xs text-center font-medium">{t('schemes_loading')}</p>
      </AgriCard>
    );
  }

  if (error || !data) {
    return (
      <AgriCard variant="warning" className="p-5 sm:p-6">
        <div className="flex items-start gap-3">
          <Landmark className="w-5 h-5 text-amber-700 shrink-0 mt-0.5" />
          <div>
            <h2 className="text-base sm:text-lg font-bold text-amber-950">{t('schemes_title')}</h2>
            <p className="text-amber-900 text-xs sm:text-sm mt-1">
              {error || t('schemes_unavailable')}
            </p>
          </div>
        </div>
      </AgriCard>
    );
  }

  const getStatusBadge = (status: MatchStatus) => {
    switch (status) {
      case 'MATCHED':
        return <AgriBadge variant="success">{t('scheme_status_matched')}</AgriBadge>;
      case 'PARTIAL':
        return <AgriBadge variant="warning">{t('scheme_status_partial')}</AgriBadge>;
      case 'NOT_MATCHED':
        return <AgriBadge variant="error">{t('scheme_status_not_matched')}</AgriBadge>;
      case 'VERIFICATION_REQUIRED':
      default:
        return <AgriBadge variant="neutral">{t('scheme_status_verification_required')}</AgriBadge>;
    }
  };

  const renderDocuments = (docs: SchemeDocumentItem[]) => {
    if (!docs || docs.length === 0) return null;
    const mandatory = docs.filter((d) => d.requirement_category === 'documented_mandatory');
    const bankVar = docs.filter((d) => d.requirement_category === 'bank_variable');
    const generalPrep = docs.filter((d) => d.requirement_category === 'general_preparation');

    const renderGroup = (title: string, items: SchemeDocumentItem[], badgeClass: string) => {
      if (items.length === 0) return null;
      return (
        <div className="mt-2">
          <span className={`inline-block text-[11px] font-semibold px-2 py-0.5 rounded ${badgeClass}`}>
            {title}
          </span>
          <ul className="mt-1 list-disc list-inside text-xs text-gray-700 space-y-0.5">
            {items.map((doc, idx) => (
              <li key={idx}>{isKn ? doc.name_kn : doc.name_en}</li>
            ))}
          </ul>
        </div>
      );
    };

    return (
      <div className="mt-3 pt-2 border-t border-gray-100">
        <div className="flex items-center gap-1.5 text-xs font-semibold text-gray-800">
          <FileText className="w-3.5 h-3.5 text-emerald-700" />
          <span>{t('schemes_documents_heading')}</span>
        </div>
        {renderGroup(t('doc_cat_mandatory'), mandatory, 'bg-emerald-50 text-emerald-800 border border-emerald-200')}
        {renderGroup(t('doc_cat_bank_variable'), bankVar, 'bg-amber-50 text-amber-800 border border-amber-200')}
        {renderGroup(t('doc_cat_general_prep'), generalPrep, 'bg-gray-100 text-gray-700 border border-gray-200')}
      </div>
    );
  };

  const kcc = data.kcc_guide;

  return (
    <AgriCard className="p-5 sm:p-6 space-y-5">
      <div className="flex items-center justify-between flex-wrap gap-2 pb-3 border-b border-slate-100">
        <div className="flex items-center space-x-3">
          <Landmark className="w-5 h-5 text-agri-700 shrink-0" />
          <h2 className="text-base sm:text-lg font-bold text-slate-900 tracking-tight">{t('schemes_title')}</h2>
        </div>
      </div>

      <p className="text-xs text-emerald-900 bg-emerald-50 border border-emerald-200 rounded-lg p-2.5 flex items-start gap-2">
        <ShieldCheck className="w-4 h-4 text-emerald-700 shrink-0 mt-0.5" />
        <span>{isKn ? data.data_minimization_note_kn : data.data_minimization_note_en}</span>
      </p>

      {/* Evaluated Schemes */}
      <div className="space-y-4">
        {data.schemes.map((scheme) => (
          <div key={scheme.scheme_id} className="border border-gray-200 rounded-xl p-4 bg-white space-y-2.5">
            <div className="flex items-start justify-between gap-2 flex-wrap">
              <div>
                <h3 className="font-semibold text-gray-900 text-base">
                  {isKn ? scheme.name_kn : scheme.name_en}
                </h3>
                <p className="text-xs text-gray-500">
                  {isKn ? scheme.authority_kn : scheme.authority_en}
                </p>
              </div>
              <div className="flex items-center gap-2 flex-wrap">
                {getStatusBadge(scheme.status)}
                <span className="text-[11px] px-2 py-0.5 rounded-full bg-gray-100 text-gray-700">
                  {scheme.verification_status === 'verified'
                    ? t('scheme_source_verified')
                    : t('scheme_source_unverified')}
                </span>
              </div>
            </div>

            <p className="text-sm text-gray-700">
              {isKn ? scheme.reason_kn : scheme.reason_en}
            </p>

            {scheme.matched_conditions.length > 0 && (
              <div className="text-xs text-emerald-800 bg-emerald-50/70 p-2 rounded">
                <span className="font-semibold">{t('schemes_matched_conditions')}: </span>
                {scheme.matched_conditions.join(', ')}
              </div>
            )}

            {scheme.contextual_farm_notes.length > 0 && (
              <div className="text-xs text-blue-900 bg-blue-50/70 p-2 rounded flex items-start gap-1.5">
                <Info className="w-3.5 h-3.5 text-blue-700 shrink-0 mt-0.5" />
                <div>
                  <span className="font-semibold">{t('schemes_contextual_notes')}: </span>
                  {scheme.contextual_farm_notes.join(', ')}
                </div>
              </div>
            )}

            {scheme.missing_information.length > 0 && (
              <div className="text-xs text-amber-900 bg-amber-50/70 p-2 rounded">
                <span className="font-semibold">{t('schemes_missing_info')}: </span>
                {scheme.missing_information.join(', ')}
              </div>
            )}

            {renderDocuments(scheme.required_documents)}

            <div className="pt-2 border-t border-gray-100 flex flex-wrap items-center justify-between gap-2 text-xs text-gray-500">
              <span>
                {t('schemes_last_verified')}: {scheme.last_verified_date}
              </span>
              <div className="flex items-center gap-3">
                {scheme.official_url && (
                  <a
                    href={scheme.official_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-emerald-700 hover:underline font-medium"
                  >
                    {t('schemes_official_portal')}
                    <ExternalLink className="w-3 h-3" />
                  </a>
                )}
                {scheme.source_document_url && (
                  <a
                    href={scheme.source_document_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-emerald-700 hover:underline font-medium"
                  >
                    {t('schemes_source_doc')}
                    <ExternalLink className="w-3 h-3" />
                  </a>
                )}
              </div>
            </div>

            <p className="text-[11px] text-gray-500 italic">
              {isKn ? scheme.disclaimer_kn : scheme.disclaimer_en}
            </p>
          </div>
        ))}
      </div>

      {/* KCC Guidance Section */}
      {kcc && (
        <div className="border border-emerald-200 rounded-xl p-4 bg-emerald-50/30 space-y-2.5">
          <div className="flex items-start justify-between gap-2 flex-wrap">
            <div>
              <h3 className="font-semibold text-gray-900 text-base">
                {isKn ? kcc.title_kn : kcc.title_en}
              </h3>
              <p className="text-xs text-gray-600">
                {isKn ? kcc.authority_kn : kcc.authority_en}
              </p>
            </div>
            <AgriBadge variant={kcc.is_source_verified ? 'success' : 'warning'}>
              {kcc.is_source_verified ? t('scheme_source_verified') : t('scheme_source_unverified')}
            </AgriBadge>
          </div>

          {(kcc.verification_warning_en || kcc.verification_warning_kn) && (
            <div className="text-xs text-amber-900 bg-amber-50 border border-amber-200 rounded p-2 flex items-start gap-1.5">
              <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
              <span>{isKn ? kcc.verification_warning_kn : kcc.verification_warning_en}</span>
            </div>
          )}

          <ul className="list-disc list-inside text-xs text-gray-700 space-y-1">
            {(isKn ? kcc.guidance_notes_kn : kcc.guidance_notes_en).map((note, idx) => (
              <li key={idx}>{note}</li>
            ))}
          </ul>

          {renderDocuments(kcc.required_documents)}

          <div className="pt-2 border-t border-emerald-100 flex flex-wrap items-center justify-between gap-2 text-xs text-gray-600">
            <span>
              {t('schemes_last_verified')}: {kcc.last_verified_date}
            </span>
            <a
              href={kcc.source_document_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 text-emerald-700 hover:underline font-medium"
            >
              {t('schemes_source_doc')}
              <ExternalLink className="w-3 h-3" />
            </a>
          </div>

          <p className="text-[11px] text-gray-600 italic">
            {isKn ? kcc.disclaimer_kn : kcc.disclaimer_en}
          </p>
        </div>
      )}

      {/* Global Disclaimer */}
      <p className="text-xs text-gray-500 border-t border-gray-200 pt-3">
        {isKn ? data.global_disclaimer_kn : data.global_disclaimer_en}
      </p>
    </AgriCard>
  );
};
