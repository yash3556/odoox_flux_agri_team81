import { useState } from "react";

import {
  createFarmer,
  createField,
  getFarmerLookup,
} from "../api";
import { useAuth } from "../auth/AuthContext";
import { Button, Card, ErrorBanner, PageHeader, StatusBadge } from "../components/ui";
import { FormGrid, Input, Select } from "../components/forms";

export default function FarmersScreen() {
  const { token } = useAuth();
  const [mobile, setMobile] = useState("");
  const [lookup, setLookup] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function findFarmer(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      setLookup(await getFarmerLookup(token, mobile));
    } catch (requestError) {
      setLookup(null);
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  async function registerFarmer(event) {
    event.preventDefault();
    const formElement = event.currentTarget;
    setBusy(true);
    setError("");
    setNotice("");
    const form = new FormData(formElement);
    try {
      const farmer = await createFarmer(token, {
        name: form.get("name"),
        mobile: form.get("mobile"),
        village: form.get("village"),
        district: form.get("district"),
      });
      setNotice(`Farmer saved: ${farmer.name}`);
      formElement.reset();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  async function registerField(event) {
    event.preventDefault();
    const formElement = event.currentTarget;
    setBusy(true);
    setError("");
    const form = new FormData(formElement);
    try {
      await createField(token, lookup.farmer.id, {
        name: form.get("name"),
        area_value: Number(form.get("area_value")),
        area_unit: form.get("area_unit"),
        crop: form.get("crop"),
      });
      setLookup(await getFarmerLookup(token, lookup.farmer.mobile));
      setNotice("Field saved.");
      formElement.reset();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PageHeader
        eyebrow="Scenario 1"
        title="Farmer and field management"
        description="Lookup a returning farmer or register a new farmer and field."
      />
      <div className="notice-banner">
        Farmer list is unavailable because the backend has no list-farmers endpoint.
        Returning-farmer lookup is integrated.
      </div>
      <ErrorBanner message={error} />
      {notice && <div className="success-banner">{notice}</div>}

      <div className="screen-grid screen-grid--two">
        <Card>
          <h2>Returning farmer lookup</h2>
          <form onSubmit={findFarmer}>
            <FormGrid>
              <Input
                label="Mobile number"
                required
                minLength={10}
                maxLength={20}
                value={mobile}
                onChange={(event) => setMobile(event.target.value)}
              />
            </FormGrid>
            <Button disabled={busy}>Lookup farmer</Button>
          </form>
          {lookup && (
            <div className="detail-panel">
              <h3>{lookup.farmer.name}</h3>
              <p>{lookup.farmer.mobile} · {lookup.farmer.village}</p>
              <StatusBadge tone="success">
                {lookup.fields.length} field(s) saved
              </StatusBadge>
            </div>
          )}
        </Card>

        <Card>
          <h2>Register new farmer</h2>
          <form onSubmit={registerFarmer}>
            <FormGrid>
              <Input label="Name" name="name" required />
              <Input label="Mobile" name="mobile" required minLength={10} />
              <Input label="Village" name="village" required />
              <Input label="District" name="district" required />
            </FormGrid>
            <Button disabled={busy}>Save farmer</Button>
          </form>
        </Card>
      </div>

      {lookup ? (
        <div className="screen-grid screen-grid--two">
          <Card>
            <h2>Fields</h2>
            {lookup.fields.length === 0 ? (
              <p>No fields saved for this farmer.</p>
            ) : (
              lookup.fields.map((field) => (
                <div className="list-row" key={field.id}>
                  <div><strong>{field.name}</strong><p>{field.crop}</p></div>
                  <StatusBadge>{field.area_acres} acres</StatusBadge>
                </div>
              ))
            )}
          </Card>
          <Card>
            <h2>Register field</h2>
            <form onSubmit={registerField}>
              <FormGrid>
                <Input label="Field name" name="name" required />
                <Input label="Area" name="area_value" type="number" min="0" step="0.01" required />
                <Select label="Area unit" name="area_unit" options={[["acre","Acre"],["bigha","Bigha"]]} />
                <Input label="Crop" name="crop" required />
              </FormGrid>
              <Button disabled={busy}>Save field</Button>
            </form>
          </Card>
        </div>
      ) : (
        <Card>
          <p>Lookup a farmer to view fields and register another field.</p>
        </Card>
      )}
    </>
  );
}
