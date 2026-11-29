import React, { useState } from "react";
import { Lock, ShieldCheck, Sparkles, User, X } from "lucide-react";
import { AgriButton } from "../components/AgriButton";
import { api, FarmerProfile, setAuthToken } from "../services/api";

interface AuthModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: (farmer: FarmerProfile) => void;
  t: (key: string) => string;
}

export const AuthModal: React.FC<AuthModalProps> = ({
  isOpen,
  onClose,
  onSuccess,
  t,
}) => {
  const [phone, setPhone] = useState("");
  const [fullName, setFullName] = useState("");
  const [otp, setOtp] = useState("123456");
  const [dpdpConsent, setDpdpConsent] = useState(true);
  const [imageConsent, setImageConsent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    // Validate 10-digit Indian mobile number
    if (!/^[6-9]\d{9}$/.test(phone.trim())) {
      setError(t("err_phone_invalid"));
      return;
    }

    if (!dpdpConsent) {
      setError(t("err_consent_required"));
      return;
    }

    setLoading(true);
    try {
      const res = await api.devLogin({
        phone_number: phone.trim(),
        otp: otp.trim(),
        full_name: fullName.trim() || undefined,
        dpdp_consent: dpdpConsent,
        image_training_consent: imageConsent,
      });

      setAuthToken(res.access_token);
      onSuccess(res.farmer);
      onClose();
    } catch (err: any) {
      setError(err.message || t("auth_error_generic"));
    } finally {
      setLoading(false);
    }
  };

  const handlePhoneChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    // Only allow numeric digits up to 10 chars
    const numeric = e.target.value.replace(/\D/g, "").slice(0, 10);
    setPhone(numeric);
  };

  const handleOtpChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const numeric = e.target.value.replace(/\D/g, "").slice(0, 6);
    setOtp(numeric);
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-sm flex items-end sm:items-center justify-center p-0 sm:p-4 overflow-y-auto">
      <div className="w-full sm:max-w-md bg-white rounded-t-3xl sm:rounded-2xl shadow-2xl border border-slate-200 overflow-hidden animate-in slide-in-from-bottom duration-200">
        {/* Mobile drag handle */}
        <div className="w-12 h-1.5 bg-slate-300 rounded-full mx-auto mt-3 sm:hidden" />

        {/* Header */}
        <div className="px-6 pt-4 pb-3 flex items-center justify-between border-b border-slate-100">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-agri-100 text-agri-800 flex items-center justify-center flex-shrink-0">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-slate-900 leading-tight">
                {t("auth_modal_title")}
              </h2>
              <span className="text-xs text-agri-700 font-semibold">
                DPDP Protected • Direct Farmer Access
              </span>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="p-1.5 text-slate-400 hover:text-slate-600 rounded-lg hover:bg-slate-100 transition-colors"
            aria-label="Close"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body */}
        <div className="p-6 space-y-4 max-h-[85vh] overflow-y-auto">
          <p className="text-xs text-slate-600 font-medium leading-relaxed">
            {t("auth_modal_desc")}
          </p>

          {error && (
            <div className="p-3 bg-red-50 border border-red-200 text-red-700 text-xs font-semibold rounded-xl flex items-center justify-between">
              <span>{error}</span>
              <button
                type="button"
                onClick={() => setError(null)}
                className="font-bold text-red-700 hover:text-red-900"
              >
                ✕
              </button>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {/* Phone Number with +91 Prefix */}
            <div>
              <label className="block text-xs font-bold text-slate-800 uppercase tracking-wider mb-1.5">
                {t("label_phone_number")} *
              </label>
              <div className="flex rounded-xl border border-slate-300 overflow-hidden focus-within:ring-2 focus-within:ring-agri-600 focus-within:border-agri-600 bg-white">
                <span className="inline-flex items-center gap-1 px-3 bg-slate-100 text-slate-700 text-sm font-bold border-r border-slate-300 select-none">
                  <span>🇮🇳</span>
                  <span>{t("auth_phone_prefix") || "+91"}</span>
                </span>
                <input
                  type="tel"
                  inputMode="numeric"
                  pattern="[0-9]*"
                  value={phone}
                  onChange={handlePhoneChange}
                  placeholder="9876543210"
                  maxLength={10}
                  required
                  className="flex-1 px-3 py-2.5 text-sm font-medium focus:outline-none min-h-[48px]"
                />
              </div>
            </div>

            {/* Farmer Full Name */}
            <div>
              <label className="block text-xs font-bold text-slate-800 uppercase tracking-wider mb-1.5">
                {t("label_full_name")}
                <span className="text-[11px] font-normal text-slate-500 lowercase ml-1">
                  ({t("hint_name_required_registration")})
                </span>
              </label>
              <div className="relative">
                <User className="w-4 h-4 text-slate-400 absolute left-3 top-3.5 pointer-events-none" />
                <input
                  type="text"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="e.g. Ramesh Gowda"
                  className="w-full pl-9 pr-3.5 py-2.5 text-sm font-medium border border-slate-300 rounded-xl focus:ring-2 focus:ring-agri-600 focus:outline-none min-h-[48px]"
                />
              </div>
            </div>

            {/* OTP with Dev Autofill Chip */}
            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label className="text-xs font-bold text-slate-800 uppercase tracking-wider">
                  {t("label_otp")} *
                </label>
                <button
                  type="button"
                  onClick={() => setOtp("123456")}
                  className="inline-flex items-center gap-1 text-[11px] font-bold text-agri-700 bg-agri-100 hover:bg-agri-200 px-2.5 py-0.5 rounded-full transition-colors"
                >
                  <Sparkles className="w-3 h-3 text-agri-700" />
                  <span>{t("auth_otp_autofill")}</span>
                </button>
              </div>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-3.5 pointer-events-none" />
                <input
                  type="text"
                  inputMode="numeric"
                  pattern="[0-9]*"
                  value={otp}
                  onChange={handleOtpChange}
                  maxLength={6}
                  required
                  className="w-full pl-9 pr-3.5 py-2.5 text-sm font-mono font-bold tracking-widest border border-slate-300 rounded-xl focus:ring-2 focus:ring-agri-600 focus:outline-none min-h-[48px]"
                />
              </div>
              <span className="block text-[11px] text-slate-500 font-medium mt-1">
                {t("hint_dev_otp")}
              </span>
            </div>

            {/* DPDP Consent Checkboxes & Plain Summary */}
            <div className="p-3.5 bg-slate-50 rounded-2xl border border-slate-200 space-y-3">
              <label className="flex items-start gap-2.5 cursor-pointer">
                <input
                  type="checkbox"
                  checked={dpdpConsent}
                  onChange={(e) => setDpdpConsent(e.target.checked)}
                  className="mt-0.5 h-4 w-4 rounded border-slate-300 text-agri-600 focus:ring-agri-500"
                />
                <span className="text-xs text-slate-700 font-medium leading-snug">
                  <strong className="text-slate-900">* </strong>
                  {t("consent_mandatory_label")}
                </span>
              </label>

              <label className="flex items-start gap-2.5 cursor-pointer">
                <input
                  type="checkbox"
                  checked={imageConsent}
                  onChange={(e) => setImageConsent(e.target.checked)}
                  className="mt-0.5 h-4 w-4 rounded border-slate-300 text-agri-600 focus:ring-agri-500"
                />
                <span className="text-xs text-slate-600 font-medium leading-snug">
                  {t("consent_image_label")}
                </span>
              </label>

              <div className="pt-2 border-t border-slate-200/80 text-[11px] text-slate-500 leading-tight">
                🔒 {t("auth_consent_summary")}
              </div>
            </div>

            {/* Action Buttons */}
            <div className="pt-2 flex gap-3">
              <AgriButton
                variant="outline"
                size="md"
                type="button"
                onClick={onClose}
                className="flex-1 min-h-[48px]"
              >
                {t("btn_cancel")}
              </AgriButton>
              <AgriButton
                variant="primary"
                size="md"
                type="submit"
                loading={loading}
                className="flex-1 min-h-[48px]"
              >
                {t("btn_submit")}
              </AgriButton>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
};
