import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { CalendarDays, Edit3, Mail, MapPin, Phone, UserRound } from "lucide-react";

import { getFarmerProfile, updateFarmerProfile } from "../../api";
import { useAuth } from "../../auth/AuthContext";
import { changeLanguage } from "../../i18n";
import { formatDate } from "../../i18n/format";
import { PageError, PageSkeleton, Toast } from "./FarmerUi";

export default function ProfilePage() {
  const { token } = useAuth();
  const { t, i18n } = useTranslation();
  const [profile, setProfile] = useState(null);
  const [draft, setDraft] = useState(null);
  const [editing, setEditing] = useState(false);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [toast, setToast] = useState(null);
  const [errorKeys, setErrorKeys] = useState({});
  const lang = i18n.language;

  const load = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const data = await getFarmerProfile(token);
      setProfile(data); setDraft(data);
    } catch (requestError) { setError(requestError.message); }
    finally { setLoading(false); }
  }, [token]);

  useEffect(() => { load(); }, [load]);

  function update(event) {
    const { name, value } = event.target;
    setDraft((current) => ({ ...current, [name]: value }));
    setErrorKeys((current) => ({ ...current, [name]: "" }));
  }

  function validate() {
    const next = {};
    if (!draft.name?.trim()) next.name = "farmerPages.errFullName";
    if (!draft.village?.trim()) next.village = "farmerPages.errVillage";
    if (!draft.district?.trim()) next.district = "farmerPages.errDistrict";
    if (draft.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(draft.email.trim())) {
      next.email = "farmerPages.errEmail";
    }
    setErrorKeys(next);
    return Object.keys(next).length === 0;
  }

  async function save(event) {
    event.preventDefault();
    if (!validate()) return;
    setBusy(true); setError("");
    try {
      const pref = draft.preferred_language || "english";
      const saved = await updateFarmerProfile(token, {
        name: draft.name.trim(),
        email: draft.email?.trim() || null,
        village: draft.village.trim(),
        district: draft.district.trim(),
        state: draft.state?.trim() || null,
        address: draft.address?.trim() || null,
        preferred_language: pref,
      });
      setProfile(saved); setDraft(saved); setEditing(false);
      await changeLanguage(saved.preferred_language === "hindi" ? "hi" : "en");
      setToast({ type: "success", messageKey: "farmerPages.profileSaved" });
    } catch (requestError) {
      setToast({ type: "error", message: requestError.message });
    } finally { setBusy(false); }
  }

  if (loading) return <PageSkeleton />;
  if (error) return <PageError message={error} onRetry={load} />;

  const initials = profile.name.split(" ").map((p) => p[0]).slice(0, 2).join("").toUpperCase();
  const missing = t("farmerPages.notProvided");
  const activeToast = toast
    ? { ...toast, message: toast.messageKey ? t(toast.messageKey) : toast.message }
    : null;

  return (
    <div className="farmer-management-page">
      <Toast toast={activeToast} onClose={() => setToast(null)} />
      <header className="farmer-page-header">
        <div>
          <span>{t("farmerPages.farmerAccount")}</span>
          <h1>{t("farmerPages.myProfile")}</h1>
          <p>{t("farmerPages.profileSubtitle")}</p>
        </div>
        {!editing && (
          <button type="button" className="farmer-button farmer-button--primary" onClick={() => { setDraft(profile); setErrorKeys({}); setEditing(true); }}>
            <Edit3 size={17} /> {t("farmerPages.editProfile")}
          </button>
        )}
      </header>

      <section className="farmer-profile-layout">
        <aside className="farmer-profile-summary">
          <div className="farmer-profile-avatar">
            {profile.profile_picture_url ? <img src={profile.profile_picture_url} alt="" /> : <span>{initials}</span>}
          </div>
          <h2>{profile.name}</h2>
          <p>{t("farmer.registeredFarmer")}</p>
          <dl>
            <div><Phone size={16} /><dt>{t("common.phone")}</dt><dd>{profile.mobile}</dd></div>
            <div><Mail size={16} /><dt>{t("farmerPages.email")}</dt><dd>{profile.email || missing}</dd></div>
            <div><MapPin size={16} /><dt>{t("farmerPages.location")}</dt><dd>{profile.village}, {profile.district}</dd></div>
            <div><CalendarDays size={16} /><dt>{t("farmerPages.memberSince")}</dt><dd>{formatDate(profile.created_at, { month: "long" }, lang) || t("farmerPages.notAvailable")}</dd></div>
          </dl>
        </aside>

        <section className="farmer-profile-panel">
          <div className="farmer-panel-heading">
            <div><span>{t("farmerPages.personalDetails")}</span><h2>{editing ? t("farmerPages.editProfile") : t("farmerPages.profileInfo")}</h2></div>
            {!editing && <UserRound size={24} />}
          </div>

          {editing ? (
            <form className="farmer-profile-form" onSubmit={save} noValidate>
              <div className="farmer-form-grid">
                <label className={`farmer-form-field${errorKeys.name ? " has-error" : ""}`}>
                  <span>{t("farmerPages.fullName")} *</span>
                  <input name="name" value={draft.name || ""} onChange={update} required />
                  {errorKeys.name && <small>{t(errorKeys.name)}</small>}
                </label>
                <label className="farmer-form-field">
                  <span>{t("farmerPages.phoneNumber")}</span>
                  <input value={profile.mobile} readOnly />
                  <small>{t("farmerPages.phoneReadonlyHint")}</small>
                </label>
                <label className={`farmer-form-field${errorKeys.email ? " has-error" : ""}`}>
                  <span>{t("farmerPages.email")}</span>
                  <input name="email" type="email" value={draft.email || ""} onChange={update} />
                  {errorKeys.email && <small>{t(errorKeys.email)}</small>}
                </label>
                <label className="farmer-form-field">
                  <span>{t("farmerPages.preferredLanguage")}</span>
                  <select name="preferred_language" value={draft.preferred_language || "english"} onChange={update}>
                    <option value="english">{t("farmerPages.langEnglish")}</option>
                    <option value="hindi">{t("farmerPages.langHindi")}</option>
                  </select>
                </label>
                <label className={`farmer-form-field${errorKeys.village ? " has-error" : ""}`}>
                  <span>{t("common.village")} *</span>
                  <input name="village" value={draft.village || ""} onChange={update} required />
                  {errorKeys.village && <small>{t(errorKeys.village)}</small>}
                </label>
                <label className={`farmer-form-field${errorKeys.district ? " has-error" : ""}`}>
                  <span>{t("common.district")} *</span>
                  <input name="district" value={draft.district || ""} onChange={update} required />
                  {errorKeys.district && <small>{t(errorKeys.district)}</small>}
                </label>
                <label className="farmer-form-field">
                  <span>{t("farmerPages.state")}</span>
                  <input name="state" value={draft.state || ""} onChange={update} />
                </label>
                <label className="farmer-form-field farmer-form-field--wide">
                  <span>{t("farmerPages.address")}</span>
                  <textarea name="address" value={draft.address || ""} onChange={update} rows="4" />
                </label>
              </div>
              <div className="farmer-form-actions">
                <button type="button" className="farmer-button farmer-button--ghost" onClick={() => { setDraft(profile); setErrorKeys({}); setEditing(false); }}>
                  {t("common.cancel")}
                </button>
                <button type="submit" className="farmer-button farmer-button--primary" disabled={busy}>
                  {busy ? t("common.saving") : t("farmerPages.saveChanges")}
                </button>
              </div>
            </form>
          ) : (
            <div className="farmer-profile-details">
              <div><span>{t("farmerPages.fullName")}</span><strong>{profile.name}</strong></div>
              <div><span>{t("farmerPages.phoneNumber")}</span><strong>{profile.mobile}</strong></div>
              <div><span>{t("farmerPages.email")}</span><strong>{profile.email || missing}</strong></div>
              <div><span>{t("farmerPages.preferredLanguage")}</span><strong>{profile.preferred_language === "hindi" ? t("farmerPages.langHindi") : t("farmerPages.langEnglish")}</strong></div>
              <div><span>{t("common.village")}</span><strong>{profile.village}</strong></div>
              <div><span>{t("common.district")}</span><strong>{profile.district}</strong></div>
              <div><span>{t("farmerPages.state")}</span><strong>{profile.state || missing}</strong></div>
              <div className="farmer-profile-details--wide"><span>{t("farmerPages.address")}</span><strong>{profile.address || missing}</strong></div>
            </div>
          )}
        </section>
      </section>
    </div>
  );
}
