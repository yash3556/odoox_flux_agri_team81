import { Card, PageHeader } from "../components/ui";

export default function IncidentScreen() {
  return (
    <>
      <PageHeader
        eyebrow="Scenario 3"
        title="Machine-stuck incidents"
        description="This interface is unavailable until incident APIs are added."
      />
      <Card>
        <div className="blocked-state">
          <span>Coming soon</span>
          <h2>Incident reporting is not connected</h2>
          <p>
            The current backend has no endpoint for stuck-machine reports,
            incident photographs, recovery actions, expenses, downtime,
            inspection or affected-reservation reassessment.
          </p>
          <ul>
            <li>Machine and job association</li>
            <li>Location and incident time</li>
            <li>Recovery timeline and expenses</li>
            <li>Machine quarantine and inspection</li>
            <li>Admin notification and queue reassessment</li>
          </ul>
        </div>
      </Card>
    </>
  );
}
