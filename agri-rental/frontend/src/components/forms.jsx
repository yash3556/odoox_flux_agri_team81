export function Field({ label, children, hint }) {
  return (
    <label className="form-field">
      <span>{label}</span>
      {children}
      {hint && <small>{hint}</small>}
    </label>
  );
}

export function Input({ label, hint, ...props }) {
  return (
    <Field label={label} hint={hint}>
      <input {...props} />
    </Field>
  );
}

export function Select({ label, hint, options, ...props }) {
  return (
    <Field label={label} hint={hint}>
      <select {...props}>
        {options.map(([value, text]) => (
          <option key={value} value={value}>{text}</option>
        ))}
      </select>
    </Field>
  );
}

export function TextArea({ label, hint, ...props }) {
  return (
    <Field label={label} hint={hint}>
      <textarea {...props} />
    </Field>
  );
}

export function FormGrid({ children }) {
  return <div className="form-grid">{children}</div>;
}
