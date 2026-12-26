import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { createVillage, listVillages } from "../api";
import { useAuth } from "../auth/AuthContext";
import { Button, Card, EmptyState, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../components/ui";
import { FormGrid, Input } from "../components/forms";

export default function VillagesScreen() {
  const { token, user } = useAuth();
  const { t } = useTranslation();
  const [villages, setVillages] = useState([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function load(q = search) {
    setLoading(true); setError("");
    try { setVillages(await listVillages(token, q)); }
    catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(""); }, [token]);

  async function add(event) {
    event.preventDefault();
    const formEl = event.currentTarget;
    setError(""); setNotice("");
    const f = new FormData(formEl);
    try {
      await createVillage(token, {
        name: f.get("name"),
        district: f.get("district") || "Indore",
        tehsil: f.get("tehsil") || null,
        distance_from_hub_km: f.get("distance") ? Number(f.get("distance")) : null,
        sarpanch_name: f.get("sarpanch_name") || null,
        sarpanch_phone: f.get("sarpanch_phone") || null,
      });
      formEl.reset();
      setNotice(t("page.addVillage"));
      await load();
    } catch (err) { setError(err.message); }
  }

  return (
    <>
      <PageHeader eyebrow={t("screens.villagesEyebrow")} title={t("screens.villagesTitle")} description={t("screens.villagesSub", { count: villages.length })} />
      <ErrorBanner message={error} />
      {notice && <div className="success-banner">{notice}</div>}
      {user?.role === "admin" && (
        <Card>
          <h2>{t("page.addVillage")}</h2>
          <form onSubmit={add}>
            <FormGrid>
              <Input label={t("page.villageName")} name="name" required />
              <Input label={t("common.district")} name="district" defaultValue="Indore" required />
              <Input label={t("common.tehsil")} name="tehsil" />
              <Input label={t("page.distanceKm")} name="distance" type="number" min="0" step="0.5" />
              <Input label={t("page.sarpanchName")} name="sarpanch_name" />
              <Input label={t("page.sarpanchPhone")} name="sarpanch_phone" />
            </FormGrid>
            <Button>{t("page.addVillage")}</Button>
          </form>
        </Card>
      )}
      <Card>
        <div className="card-heading">
          <h2>{t("page.allVillages")}</h2>
          <div className="inline-controls">
            <Input label={t("common.search")} value={search} onChange={(e) => setSearch(e.target.value)} />
            <Button onClick={() => load(search)}>{t("common.filter")}</Button>
          </div>
        </div>
        {loading ? <LoadingState /> : villages.length === 0 ? <EmptyState title={t("page.noVillagesFound")} description={t("page.noVillagesSub")} /> : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>{t("common.village")}</th><th>{t("common.tehsil")}</th><th>{t("common.district")}</th><th>{t("common.distance")}</th><th>{t("common.farmers")}</th><th>{t("common.status")}</th></tr></thead>
              <tbody>
                {villages.map((v) => (
                  <tr key={v.id}>
                    <td><strong>{v.name}</strong></td>
                    <td>{v.tehsil || "—"}</td>
                    <td>{v.district}</td>
                    <td>{v.distance_from_hub_km != null ? `${v.distance_from_hub_km} km` : "—"}</td>
                    <td>{v.farmer_count}</td>
                    <td><StatusBadge tone={v.is_active ? "success" : "warning"}>{v.is_active ? "active" : "inactive"}</StatusBadge></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}
