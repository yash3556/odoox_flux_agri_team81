import { useState } from "react";

import { PageHeader } from "../components/ui";
import CalendarPanel from "../components/scheduling/CalendarPanel";
import QueuePanel from "../components/scheduling/QueuePanel";
import RainfallPanel from "../components/scheduling/RainfallPanel";
import ReservationPanel from "../components/scheduling/ReservationPanel";
import TravelPanel from "../components/scheduling/TravelPanel";

const tabs = [
  ["calendar", "Calendar"],
  ["queue", "FCFS queue"],
  ["rainfall", "Rainfall"],
  ["reservations", "Reservations"],
  ["travel", "Travel times"],
];

export default function SchedulingScreen() {
  const [tab, setTab] = useState("calendar");
  return (
    <>
      <PageHeader
        eyebrow="Scenario 2"
        title="Scheduling and weather operations"
        description="Use actual backend availability, queue, rainfall and reservation data."
      />
      <div className="tab-bar">
        {tabs.map(([value, label]) => (
          <button
            key={value}
            className={tab === value ? "active" : ""}
            onClick={() => setTab(value)}
          >
            {label}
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
