import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { createFarmer, createField, getFarmerLookup, listFarmers, listVillages } from "../api";
import { useAuth } from "../auth/AuthContext";
import { tEnum } from "../i18n/helpers";
import { Button, Card, EmptyState, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../components/ui";
import { FormGrid, Input, Select } from "../components/forms";

export default function FarmersScreen() {
  const { token } = useAuth();
  const { t } = useTranslation();
  const [farmers, setFarmers] = useState([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [villages, setVillages] = useState([]);
  const [lookup, setLookup] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function load(q = search) {
    setLoading(true);
    setError("");
    try {
      const [res, vil] = await Promise.all([listFarmers(token, { search: q, pageSize: 100 }), listVillages(token)]);
      setFarmers(res.items || []);
      setTotal(res.total || 0);
      setVillages(vil);
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(""); }, [token]);

  async function selectFarmer(mobile) {
    setBusy(true); setError("");
    try { setLookup(await getFarmerLookup(token, mobile)); }
    catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function registerFarmer(event) {
    event.preventDefault();
    const formEl = event.currentTarget;
    setBusy(true); setError(""); setNotice("");
    const f = new FormData(formEl);
    try {
      const farmer = await createFarmer(token, { name: f.get("name"), mobile: f.get("mobile"), village: f.get("village"), district: f.get("district") });
      setNotice(`${farmer.name}`);
      formEl.reset();
      await load();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function registerField(event) {
    event.preventDefault();
    const formEl = event.currentTarget;
    setBusy(true); setError(""); setNotice("");
    const f = new FormData(formEl);
    try {
      await createField(token, lookup.farmer.id, { name: f.get("name"), area_value: Number(f.get("area_value")), area_unit: f.get("area_unit"), crop: f.get("crop") });
      setLookup(await getFarmerLookup(token, lookup.farmer.mobile));
      setNotice(t("page.saveField"));
      formEl.reset();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  return (
    <>
      <PageHeader eyebrow={t("screens.farmersEyebrow")} title={t("screens.farmersTitle")} description={t("screens.farmersSub", { count: total })} />
      <ErrorBanner message={error} />
      {notice && <div className="success-banner">{notice}</div>}

      <div className="screen-grid screen-grid--two">
        <Card>
          <h2>{t("page.registerFarmer")}</h2>
          <form onSubmit={registerFarmer}>
            <FormGrid>
              <Input label={t("common.name")} name="name" required />
              <Input label={t("common.mobile")} name="mobile" required minLength={10} />
              <Input label={t("common.village")} name="village" list="village-opts" required />
              <Input label={t("common.district")} name="district" defaultValue="Indore" required />
            </FormGrid>
            <datalist id="village-opts">{villages.map((v) => <option key={v.id} value={v.name} />)}</datalist>
            <Button disabled={busy}>{t("page.saveFarmer")}</Button>
          </form>
        </Card>

        <Card>
          <h2>{t("page.searchListFarmers")}</h2>
          <div className="inline-controls">
            <Input label={t("page.searchFarmerLabel")} value={search} onChange={(e) => setSearch(e.target.value)} />
            <Button onClick={() => load(search)}>{t("common.search")}</Button>
          </div>
          {loading ? <LoadingState /> : farmers.length === 0 ? <EmptyState title={t("page.noFarmersFound")} description={t("page.noFarmersSub")} /> : (
            <div className="table-wrap" style={{ maxHeight: 320, overflowY: "auto" }}>
              <table>
                <thead><tr><th>{t("common.name")}</th><th>{t("common.mobile")}</th><th>{t("common.village")}</th><th></th></tr></thead>
                <tbody>
                  {farmers.map((f) => (
                    <tr key={f.id}>
                      <td>{f.name}</td><td>{f.mobile}</td><td>{f.village}</td>
                      <td><button className="link-button" onClick={() => selectFarmer(f.mobile)}>{t("common.fields")}</button></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </div>

      {lookup && (
        <div className="screen-grid screen-grid--two">
          <Card>
            <h2>{lookup.farmer.name} — {t("common.fields")}</h2>
            <p>{lookup.farmer.mobile} · {lookup.farmer.village}, {lookup.farmer.district}</p>
            {lookup.fields.length === 0 ? <p>{t("page.noFieldsSaved")}</p> : lookup.fields.map((field) => (
              <div className="list-row" key={field.id}>
                <div><strong>{field.name}</strong><p>{field.crop}</p></div>
                <StatusBadge>{`${field.area_acres} ${tEnum(t, "acre")} (${field.area_value} ${tEnum(t, field.area_unit)})`}</StatusBadge>
              </div>
            ))}
          </Card>
          <Card>
            <h2>{t("page.addFieldFor", { name: lookup.farmer.name })}</h2>
            <form onSubmit={registerField}>
              <FormGrid>
                <Input label={t("page.fieldName")} name="name" required />
                <Input label={t("common.area")} name="area_value" type="number" min="0.01" step="0.01" required />
                <Select label={t("common.unit")} name="area_unit" options={[["acre", tEnum(t, "acre")], ["bigha", tEnum(t, "bigha")]]} />
                <Input label={t("common.crop")} name="crop" required />
              </FormGrid>
              <Button disabled={busy}>{t("page.saveField")}</Button>
            </form>
          </Card>
        </div>
      )}
    </>
  );
}
