import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { ArrowLeft, CalendarDays, Droplets, MapPin, Ruler, Sprout, Tractor } from "lucide-react";
import { Link, useParams } from "react-router-dom";

import { getFarmerDashboard, getFarmerField } from "../../api";
import { useAuth } from "../../auth/AuthContext";
import { formatDate } from "../../i18n/format";
import { tEnum } from "../../i18n/helpers";
import { PageError, PageSkeleton } from "./FarmerUi";

const soilKey = (v) => `soil.${String(v || "").toLowerCase().replace(/\s+/g, "_")}`;
const irrKey = (v) => `irrigation.${String(v || "").toLowerCase().replace(/\s+/g, "_")}`;

export default function FieldDetailsPage() {
  const { token } = useAuth();
  const { t, i18n } = useTranslation();
  const { fieldId } = useParams();
  const [field, setField] = useState(null);
  const [bookings, setBookings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const lang = i18n.language;

  const load = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const [fieldData, dashboard] = await Promise.all([
        getFarmerField(token, fieldId), getFarmerDashboard(token),
      ]);
      setField(fieldData);
      setBookings((dashboard.bookings || []).filter((b) => b.field_id === fieldId));
    } catch (requestError) { setError(requestError.message); }
    finally { setLoading(false); }
  }, [token, fieldId]);

  useEffect(() => { load(); }, [load]);

  if (loading) return <PageSkeleton />;
  if (error) return <PageError message={error} onRetry={load} />;

  const missing = t("farmerPages.notProvided");

  return (
    <div className="farmer-management-page">
      <Link className="farmer-back-link" to="/app/farmer/fields">
        <ArrowLeft size={16} /> {t("farmerPages.backToFields")}
      </Link>
      <header className="farmer-page-header farmer-page-header--details">
        <div>
          <span>{t("farmerPages.fieldDetails")}</span>
          <h1>{field.name}</h1>
          <p>{field.address || `${field.village}, ${field.district}`}</p>
        </div>
        <Link className="farmer-button farmer-button--primary" to="/app/farmer#book-machinery">
          <Tractor size={17} /> {t("farmer.bookMachinery")}
        </Link>
      </header>

      <div className="farmer-field-details-grid">
        <section className="farmer-detail-card farmer-detail-card--hero">
          <div>
            <Sprout size={34} />
            <span>{t("farmerPages.acresCount", { count: field.area_acres })}</span>
            <p>{field.area_value} {tEnum(t, field.area_unit)}</p>
          </div>
          <dl>
            <div><Sprout size={17} /><dt>{t("common.crop")}</dt><dd>{field.crop}</dd></div>
            <div><Droplets size={17} /><dt>{t("farmerPages.soilType")}</dt><dd>{field.soil_type ? t(soilKey(field.soil_type), { defaultValue: field.soil_type }) : missing}</dd></div>
            <div><Droplets size={17} /><dt>{t("farmerPages.irrigation")}</dt><dd>{field.irrigation_type ? t(irrKey(field.irrigation_type), { defaultValue: field.irrigation_type }) : missing}</dd></div>
            <div><Ruler size={17} /><dt>{t("farmerPages.conversion")}</dt><dd>{t("farmerPages.acresPerUnit", { value: field.conversion_acres_per_unit })}</dd></div>
          </dl>
        </section>

        <section className="farmer-detail-card">
          <div className="farmer-panel-heading">
            <div><span>{t("farmerPages.location")}</span><h2>{t("farmerPages.fieldLocation")}</h2></div>
            <MapPin size={22} />
          </div>
          <dl className="farmer-detail-list">
            <div><dt>{t("common.village")}</dt><dd>{field.village}</dd></div>
            <div><dt>{t("common.district")}</dt><dd>{field.district}</dd></div>
            <div><dt>{t("farmerPages.state")}</dt><dd>{field.state || missing}</dd></div>
            <div><dt>{t("farmerPages.address")}</dt><dd>{field.address || missing}</dd></div>
            <div><dt>{t("farmerPages.coordinates")}</dt><dd>{field.latitude != null && field.longitude != null ? `${field.latitude}, ${field.longitude}` : missing}</dd></div>
          </dl>
        </section>

        <section className="farmer-detail-card">
          <div className="farmer-panel-heading">
            <div><span>{t("common.notes")}</span><h2>{t("farmerPages.additionalInfo")}</h2></div>
          </div>
          <p className="farmer-detail-note">{field.notes || t("farmerPages.noExtraNotes")}</p>
          <p className="farmer-detail-created">{t("farmerPages.registeredOn", { date: formatDate(field.created_at, {}, lang) || t("common.notSet") })}</p>
        </section>

        <section className="farmer-detail-card farmer-detail-card--wide">
          <div className="farmer-panel-heading">
            <div><span>{t("farmerPages.bookingHistory")}</span><h2>{t("farmerPages.previousBookings")}</h2></div>
            <CalendarDays size={22} />
          </div>
          {bookings.length === 0 ? (
            <div className="farmer-detail-empty">
              <CalendarDays size={24} />
              <strong>{t("farmerPages.noPreviousBookings")}</strong>
              <p>{t("farmerPages.previousBookingsEmpty")}</p>
            </div>
          ) : (
            <div className="farmer-history-list">
              {bookings.map((booking) => (
                <article key={booking.id}>
                  <div>
                    <strong>{booking.rental_type ? tEnum(t, booking.rental_type) : t("farmerPages.machineryRequest")}</strong>
                    <p>{formatDate(booking.requested_date, {}, lang) || t("common.notSet")}</p>
                  </div>
                  <span>{tEnum(t, booking.status)}</span>
                </article>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
