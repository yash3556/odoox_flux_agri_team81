import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

// Store enum keys in DB (or exact backend values) and translate only on screen.
const soilOptions = [
  ["Black soil", "soil.black_soil"],
  ["Clay", "soil.clay"],
  ["Loam", "soil.loam"],
  ["Red soil", "soil.red_soil"],
  ["Sandy", "soil.sandy"],
  ["Alluvial", "soil.alluvial"],
];
const irrigationOptions = [
  ["Rainfed", "irrigation.rainfed"],
  ["Canal", "irrigation.canal"],
  ["Borewell", "irrigation.borewell"],
  ["Drip", "irrigation.drip"],
  ["Sprinkler", "irrigation.sprinkler"],
  ["Other", "irrigation.other"],
];

function emptyValues(profile) {
  return {
    name: "", area_value: "", area_unit: "acre", crop: "", soil_type: "",
    village: profile?.village || "", district: profile?.district || "",
    state: profile?.state || "", address: "", irrigation_type: "",
    notes: "", latitude: "", longitude: "",
  };
}

function normalizedValues(profile, initial) {
  const values = { ...emptyValues(profile), ...initial };
  return Object.fromEntries(Object.entries(values).map(([k, v]) => [k, v ?? ""]));
}

export default function FieldForm({ initial, profile, busy, onSubmit, onCancel }) {
  const { t } = useTranslation();
  const [values, setValues] = useState(() => normalizedValues(profile, initial));
  const [errorKeys, setErrorKeys] = useState({});

  useEffect(() => {
    setValues(normalizedValues(profile, initial));
  }, [initial, profile]);

  function update(event) {
    const { name, value } = event.target;
    setValues((current) => ({ ...current, [name]: value }));
    setErrorKeys((current) => ({ ...current, [name]: "" }));
  }

  function validate() {
    const next = {};
    if (!values.name.trim()) next.name = "farmerPages.errFieldName";
    if (!values.area_value || Number(values.area_value) <= 0) next.area_value = "farmerPages.errArea";
    if (!values.crop.trim()) next.crop = "farmerPages.errCrop";
    if (!values.village.trim()) next.village = "farmerPages.errVillage";
    if (!values.district.trim()) next.district = "farmerPages.errDistrict";
    if (values.latitude !== "" && (Number(values.latitude) < -90 || Number(values.latitude) > 90)) {
      next.latitude = "farmerPages.errLat";
    }
    if (values.longitude !== "" && (Number(values.longitude) < -180 || Number(values.longitude) > 180)) {
      next.longitude = "farmerPages.errLng";
    }
    setErrorKeys(next);
    return Object.keys(next).length === 0;
  }

  function submit(event) {
    event.preventDefault();
    if (!validate()) return;
    onSubmit({
      name: values.name.trim(),
      area_value: Number(values.area_value),
      area_unit: values.area_unit,
      crop: values.crop.trim(),
      soil_type: values.soil_type || null,
      village: values.village.trim(),
      district: values.district.trim(),
      state: values.state.trim() || null,
      address: values.address.trim() || null,
      irrigation_type: values.irrigation_type || null,
      notes: values.notes.trim() || null,
      latitude: values.latitude === "" ? null : Number(values.latitude),
      longitude: values.longitude === "" ? null : Number(values.longitude),
    });
  }

  function field(name, labelKey, type = "text", options = {}) {
    return (
      <label className={`farmer-form-field${errorKeys[name] ? " has-error" : ""}`}>
        <span>{t(labelKey)}{options.required ? " *" : ""}</span>
        <input
          name={name} type={type} value={values[name]} onChange={update}
          min={options.min} max={options.max} step={options.step} required={options.required}
        />
        {errorKeys[name] && <small>{t(errorKeys[name])}</small>}
      </label>
    );
  }

  return (
    <form className="farmer-field-form" onSubmit={submit} noValidate>
      <div className="farmer-form-grid">
        {field("name", "page.fieldName", "text", { required: true })}
        {field("area_value", "farmerPages.totalLandArea", "number", { required: true, min: 0.01, step: 0.01 })}
        <label className="farmer-form-field">
          <span>{t("farmerPages.areaUnitLabel")} *</span>
          <select name="area_unit" value={values.area_unit} onChange={update}>
            <option value="acre">{t("status.acre")}</option>
            <option value="bigha">{t("status.bigha")}</option>
          </select>
        </label>
        {field("crop", "farmerPages.cropType", "text", { required: true })}
        <label className="farmer-form-field">
          <span>{t("farmerPages.soilType")}</span>
          <select name="soil_type" value={values.soil_type} onChange={update}>
            <option value="">{t("farmerPages.selectSoil")}</option>
            {soilOptions.map(([val, key]) => <option key={val} value={val}>{t(key)}</option>)}
          </select>
        </label>
        <label className="farmer-form-field">
          <span>{t("farmerPages.irrigationType")}</span>
          <select name="irrigation_type" value={values.irrigation_type} onChange={update}>
            <option value="">{t("farmerPages.selectIrrigation")}</option>
            {irrigationOptions.map(([val, key]) => <option key={val} value={val}>{t(key)}</option>)}
          </select>
        </label>
        {field("village", "common.village", "text", { required: true })}
        {field("district", "common.district", "text", { required: true })}
        {field("state", "farmerPages.state")}
        {field("address", "farmerPages.fieldAddress")}
        {field("latitude", "farmerPages.latitude", "number", { min: -90, max: 90, step: "any" })}
        {field("longitude", "farmerPages.longitude", "number", { min: -180, max: 180, step: "any" })}
        <label className="farmer-form-field farmer-form-field--wide">
          <span>{t("farmerPages.additionalNotes")}</span>
          <textarea name="notes" value={values.notes} onChange={update} rows="4" />
        </label>
      </div>
      <div className="farmer-form-actions">
        <button type="button" className="farmer-button farmer-button--ghost" onClick={onCancel}>
          {t("common.cancel")}
        </button>
        <button type="submit" className="farmer-button farmer-button--primary" disabled={busy}>
          {busy ? t("common.saving") : initial ? t("farmerPages.saveChanges") : t("farmerPages.addField")}
        </button>
      </div>
    </form>
  );
}
