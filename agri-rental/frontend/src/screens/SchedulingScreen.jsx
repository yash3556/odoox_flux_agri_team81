import { useState } from "react";
import { useTranslation } from "react-i18next";

import { PageHeader } from "../components/ui";
import CalendarPanel from "../components/scheduling/CalendarPanel";
import QueuePanel from "../components/scheduling/QueuePanel";
import RainfallPanel from "../components/scheduling/RainfallPanel";
import ReservationPanel from "../components/scheduling/ReservationPanel";
import TravelPanel from "../components/scheduling/TravelPanel";

const tabKeys = ["calendar", "queue", "rainfall", "reservations", "travel"];

export default function SchedulingScreen() {
  const { t } = useTranslation();
  const [tab, setTab] = useState("calendar");
  return (
    <>
      <PageHeader
        eyebrow={t("screens.schedulingEyebrow")}
        title={t("screens.schedulingTitle")}
        description={t("screens.schedulingSub")}
      />
      <div className="tab-bar">
        {tabKeys.map((value) => (
          <button
            key={value}
            className={tab === value ? "active" : ""}
            onClick={() => setTab(value)}
          >
            {t(`scheduling.${value}`)}
          </button>
        ))}
      </div>
      {tab === "calendar" && <CalendarPanel />}
      {tab === "queue" && <QueuePanel />}
      {tab === "rainfall" && <RainfallPanel />}
      {tab === "reservations" && <ReservationPanel />}
      {tab === "travel" && <TravelPanel />}
    </>
  );
}
