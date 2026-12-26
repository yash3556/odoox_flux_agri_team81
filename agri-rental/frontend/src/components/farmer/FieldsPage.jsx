import { useCallback, useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { Droplets, Edit3, Eye, MapPin, Plus, Search, Sprout, Trash2 } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";

import {
  createFarmerField, deleteFarmerField, getFarmerFields,
  getFarmerProfile, updateFarmerField,
} from "../../api";
import { useAuth } from "../../auth/AuthContext";
import FieldForm from "./FieldForm";
import { ConfirmDialog, PageError, PageSkeleton, Toast } from "./FarmerUi";

const soilKey = (v) => `soil.${String(v || "").toLowerCase().replace(/\s+/g, "_")}`;

export default function FieldsPage() {
  const { token } = useAuth();
  const { t } = useTranslation();
  const [searchParams] = useSearchParams();
  const [fields, setFields] = useState([]);
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [toast, setToast] = useState(null);
  const [query, setQuery] = useState("");
  const [soilFilter, setSoilFilter] = useState("");
  const [cropFilter, setCropFilter] = useState("");
  const [editingField, setEditingField] = useState(null);
  const [showForm, setShowForm] = useState(searchParams.get("action") === "add");
  const [deleteField, setDeleteField] = useState(null);

  const load = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const [fieldData, profileData] = await Promise.all([
        getFarmerFields(token), getFarmerProfile(token),
      ]);
      setFields(fieldData); setProfile(profileData);
    } catch (requestError) { setError(requestError.message); }
    finally { setLoading(false); }
  }, [token]);

  useEffect(() => { load(); }, [load]);

  const soilTypes = useMemo(
    () => [...new Set(fields.map((f) => f.soil_type).filter(Boolean))].sort(),
    [fields],
  );
  const crops = useMemo(
    () => [...new Set(fields.map((f) => f.crop).filter(Boolean))].sort(),
    [fields],
  );
  const visibleFields = fields.filter((f) => {
    const text = `${f.name} ${f.village} ${f.district} ${f.crop}`.toLowerCase();
    return text.includes(query.toLowerCase()) && (!soilFilter || f.soil_type === soilFilter) && (!cropFilter || f.crop === cropFilter);
  });

  async function saveField(payload) {
    setBusy(true); setError("");
    try {
      if (editingField) {
        await updateFarmerField(token, editingField.id, payload);
        setToast({ type: "success", messageKey: "farmerPages.fieldSaved" });
      } else {
        await createFarmerField(token, payload);
        setToast({ type: "success", messageKey: "farmerPages.fieldAdded" });
      }
      setShowForm(false); setEditingField(null);
      await load();
    } catch (requestError) {
      setToast({ type: "error", message: requestError.message });
    } finally { setBusy(false); }
  }

  async function removeField() {
    setBusy(true);
    try {
      await deleteFarmerField(token, deleteField.id);
      setDeleteField(null);
      setToast({ type: "success", messageKey: "farmerPages.fieldDeleted" });
      await load();
    } catch (requestError) {
      setToast({ type: "error", message: requestError.message });
    } finally { setBusy(false); }
  }

  if (loading) return <PageSkeleton />;
  if (error) return <PageError message={error} onRetry={load} />;

  const activeToast = toast
    ? { ...toast, message: toast.messageKey ? t(toast.messageKey) : toast.message }
    : null;

  return (
    <div className="farmer-management-page">
      <Toast toast={activeToast} onClose={() => setToast(null)} />
      <header className="farmer-page-header">
        <div>
          <span>{t("farmerPages.landManagement")}</span>
          <h1>{t("farmer.myFields")}</h1>
          <p>{t("farmerPages.fieldsSubtitle")}</p>
        </div>
        <button type="button" className="farmer-button farmer-button--primary" onClick={() => { setEditingField(null); setShowForm(true); }}>
          <Plus size={17} /> {t("farmerPages.addNewField")}
        </button>
      </header>

      {showForm && (
        <section className="farmer-form-modal" aria-labelledby="field-form-title">
          <div className="farmer-form-modal__header">
            <div>
              <span>{editingField ? t("farmerPages.updateField") : t("farmerPages.registerField")}</span>
              <h2 id="field-form-title">{editingField ? t("farmerPages.editField") : t("farmerPages.addNewField")}</h2>
            </div>
            <button type="button" aria-label={t("farmerPages.closeFieldForm")} onClick={() => setShowForm(false)}>×</button>
          </div>
          <FieldForm initial={editingField} profile={profile} busy={busy} onSubmit={saveField} onCancel={() => setShowForm(false)} />
        </section>
      )}

      <section className="farmer-field-toolbar">
        <label>
          <Search size={17} />
          <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder={t("farmerPages.searchFieldsPh")} />
        </label>
        <select value={soilFilter} onChange={(e) => setSoilFilter(e.target.value)}>
          <option value="">{t("farmerPages.allSoilTypes")}</option>
          {soilTypes.map((item) => <option key={item} value={item}>{t(soilKey(item), { defaultValue: item })}</option>)}
        </select>
        <select value={cropFilter} onChange={(e) => setCropFilter(e.target.value)}>
          <option value="">{t("farmerPages.allCrops")}</option>
          {crops.map((item) => <option key={item} value={item}>{item}</option>)}
        </select>
      </section>

      {visibleFields.length === 0 ? (
        <section className="farmer-empty-panel">
          <span><Sprout size={28} /></span>
          <h2>{fields.length === 0 ? t("farmer.noFields") : t("farmerPages.noMatchingFields")}</h2>
          <p>{fields.length === 0 ? t("farmer.noFieldsSub") : t("farmerPages.tryAnotherFilter")}</p>
          {fields.length === 0 && (
            <button type="button" className="farmer-button farmer-button--primary" onClick={() => { setEditingField(null); setShowForm(true); }}>
              <Plus size={17} /> {t("farmerPages.addFirstField")}
            </button>
          )}
        </section>
      ) : (
        <div className="farmer-field-card-grid">
          {visibleFields.map((field) => (
            <article className="farmer-field-card" key={field.id}>
              <div className="farmer-field-card__visual">
                <Sprout size={30} />
                <span>{t("farmerPages.acresCount", { count: field.area_acres })}</span>
              </div>
              <div className="farmer-field-card__content">
                <div><span>{t("farmer.field")}</span><h2>{field.name}</h2></div>
                <dl>
                  <div><Sprout size={15} /><dt>{t("common.crop")}</dt><dd>{field.crop}</dd></div>
                  <div><Droplets size={15} /><dt>{t("farmerPages.soil")}</dt><dd>{field.soil_type ? t(soilKey(field.soil_type), { defaultValue: field.soil_type }) : t("farmerPages.notProvided")}</dd></div>
                  <div><MapPin size={15} /><dt>{t("farmerPages.location")}</dt><dd>{field.village}, {field.district}</dd></div>
                </dl>
                <div className="farmer-field-card__actions">
                  <Link to={`/app/farmer/fields/${field.id}`}><Eye size={16} /> {t("farmerPages.viewDetails")}</Link>
                  <button type="button" onClick={() => { setEditingField(field); setShowForm(true); }}><Edit3 size={16} /> {t("common.edit")}</button>
                  <button type="button" className="danger" onClick={() => setDeleteField(field)}><Trash2 size={16} /> {t("common.delete")}</button>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}

      {deleteField && (
        <ConfirmDialog
          title={t("farmerPages.deleteTitle", { name: deleteField.name })}
          description={t("farmerPages.deleteDesc")}
          confirmLabel={t("farmerPages.deleteField")}
          busy={busy}
          onConfirm={removeField}
          onCancel={() => setDeleteField(null)}
        />
      )}
    </div>
  );
}
