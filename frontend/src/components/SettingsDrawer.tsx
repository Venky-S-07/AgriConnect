import React from "react";
import {
  AlertTriangle,
  Download,
  FileText,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import { FarmerProfile } from "../services/api";
import { AgriCard } from "./AgriCard";
import { AgriBadge } from "./AgriBadge";
import { AgriButton } from "./AgriButton";

export interface SettingsDrawerProps {
  farmer: FarmerProfile;
  onWithdrawConsent: () => void;
  onReenableConsent: () => void;
  onToggleImageConsent: (val: boolean) => void;
  onExportData: () => void;
  onDeleteAccount: () => void;
  t: (key: string) => string;
  id?: string;
}

export const SettingsDrawer: React.FC<SettingsDrawerProps> = ({
  farmer,
  onWithdrawConsent,
  onReenableConsent,
  onToggleImageConsent,
  onExportData,
  onDeleteAccount,
  t,
  id = "settings-section",
}) => {
  const consentedDate = (() => {
    try {
      return new Date(farmer.dpdp_consent_time).toLocaleDateString("en-IN", {
        timeZone: "Asia/Kolkata",
        year: "numeric",
        month: "short",
        day: "numeric",
      });
    } catch {
      return farmer.dpdp_consent_time;
    }
  })();

  return (
    <section id={id} className="mb-10 scroll-mt-48 md:scroll-mt-36" aria-labelledby="settings-heading">
      <AgriCard variant="default" padding="lg">
        {/* Main Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-5 border-b border-slate-200">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-agri-100 text-agri-800 flex items-center justify-center flex-shrink-0">
              <Shield className="w-5 h-5 text-agri-700" />
            </div>
            <div>
              <h2 id="settings-heading" className="text-lg font-bold text-slate-900 tracking-tight">
                {t("settings_title")}
              </h2>
              <p className="text-xs text-slate-500 font-medium mt-0.5">
                {t("consent_panel_title")}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <AgriBadge variant={farmer.dpdp_consent ? "success" : "warning"} size="sm" dot>
              {farmer.dpdp_consent ? "DPDP Active" : "Consent Inactive"}
            </AgriBadge>
            <AgriBadge variant="neutral" size="sm">
              {farmer.dpdp_policy_version}
            </AgriBadge>
          </div>
        </div>

        {/* Settings Groups */}
        <div className="divide-y divide-slate-100">
          {/* 1. General Data Processing Consent */}
          <div className="py-4.5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="space-y-1 max-w-xl">
              <div className="flex items-center gap-2">
                {farmer.dpdp_consent ? (
                  <ShieldCheck className="w-4 h-4 text-emerald-600" />
                ) : (
                  <ShieldAlert className="w-4 h-4 text-amber-600" />
                )}
                <span className="text-sm font-bold text-slate-800">
                  {t("settings_consent_section")}
                </span>
              </div>
              <p className="text-xs text-slate-600 font-medium leading-relaxed">
                {farmer.dpdp_consent
                  ? t("consent_status_active")
                  : t("consent_status_withdrawn")}
              </p>
              <div className="flex items-center gap-3 text-[11px] text-slate-500 pt-0.5">
                <span>
                  {t("settings_policy_label")}: <strong>{farmer.dpdp_policy_version}</strong>
                </span>
                <span>•</span>
                <span>
                  {t("settings_consented_label")}: <strong>{consentedDate}</strong>
                </span>
              </div>
            </div>

            <div>
              {farmer.dpdp_consent ? (
                <AgriButton
                  variant="outline"
                  size="sm"
                  onClick={onWithdrawConsent}
                  className="text-amber-800 border-amber-300 hover:bg-amber-50 w-full sm:w-auto"
                >
                  {t("btn_withdraw_consent")}
                </AgriButton>
              ) : (
                <AgriButton
                  variant="primary"
                  size="sm"
                  onClick={onReenableConsent}
                  className="w-full sm:w-auto"
                >
                  {t("btn_reenable_consent")}
                </AgriButton>
              )}
            </div>
          </div>

          {/* 2. Optional Crop Image Model Training Consent */}
          <div className="py-4.5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="space-y-1 max-w-xl">
              <span className="text-sm font-bold text-slate-800 block">
                {t("settings_image_section")}
              </span>
              <p className="text-xs text-slate-600 font-medium">
                {t("toggle_image_consent")}
              </p>
              <span className="text-[11px] text-slate-500 block">
                Status:{" "}
                <strong className={farmer.image_training_consent ? "text-emerald-700 font-semibold" : "text-slate-600"}>
                  {farmer.image_training_consent
                    ? t("settings_image_status_granted")
                    : t("settings_image_status_inactive")}
                </strong>
              </span>
            </div>

            <div className="flex items-center gap-3">
              <label className="relative inline-flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={farmer.image_training_consent}
                  onChange={(e) => onToggleImageConsent(e.target.checked)}
                  className="sr-only peer"
                />
                <div className="w-11 h-6 bg-slate-200 peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-agri-500 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-slate-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-agri-600" />
              </label>
            </div>
          </div>

          {/* 3. Data Portability & Backup */}
          <div className="py-4.5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="space-y-1 max-w-xl">
              <div className="flex items-center gap-2">
                <FileText className="w-4 h-4 text-slate-600" />
                <span className="text-sm font-bold text-slate-800">
                  {t("btn_export_data")}
                </span>
              </div>
              <p className="text-xs text-slate-600 font-medium leading-relaxed">
                Download a complete, portable JSON backup of all your farm parcels, crops, and agronomic settings.
              </p>
            </div>

            <AgriButton
              variant="outline"
              size="sm"
              icon={<Download className="w-4 h-4" />}
              onClick={onExportData}
              className="w-full sm:w-auto"
            >
              {t("btn_export_data")}
            </AgriButton>
          </div>

          {/* 4. Danger Zone: Permanent Account Purge */}
          <div className="pt-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-rose-50/50 -mx-4 sm:-mx-6 -mb-4 sm:-mb-6 p-4 sm:p-6 rounded-b-2xl border-t border-rose-200">
            <div className="space-y-1 max-w-xl">
              <div className="flex items-center gap-2 text-rose-800">
                <AlertTriangle className="w-4 h-4 text-rose-700" />
                <span className="text-sm font-bold">
                  {t("permanent_data_deletion")}
                </span>
              </div>
              <p className="text-xs text-slate-600 font-medium">
                {t("delete_account_desc")}
              </p>
            </div>

            <AgriButton
              variant="danger"
              size="sm"
              icon={<Trash2 className="w-4 h-4" />}
              onClick={onDeleteAccount}
              className="w-full sm:w-auto"
            >
              {t("btn_delete_account")}
            </AgriButton>
          </div>
        </div>
      </AgriCard>
    </section>
  );
};
