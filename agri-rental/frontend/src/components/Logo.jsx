export default function Logo({ size = 36, showText = false, lightText = false, subtitle = "Agri Rentals" }) {
  return (
    <span className="dharti-logo" style={{ display: "inline-flex", alignItems: "center", gap: 10 }}>
      <svg
        width={size}
        height={size}
        viewBox="0 0 64 64"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        style={{ flexShrink: 0, display: "block" }}
      >
        <rect width="64" height="64" rx="12" fill="#232B4D" />
        <path d="M18 33a14 14 0 0 1 28 0z" fill="#D4A64A" />
        <g fill="none" stroke="#F7F4EC" strokeWidth="3.5" strokeLinecap="round">
          <path d="M10 39Q32 33 54 39" />
          <path d="M12 47Q32 40 52 47" />
          <path d="M19 55Q32 49 45 55" />
        </g>
      </svg>
      {showText && (
        <span style={{ display: "grid", lineHeight: 1.1, color: lightText ? "#F7F4EC" : "var(--dh-text)" }}>
          <strong style={{ fontFamily: "'Fraunces', Georgia, serif", fontSize: size * 0.5, fontWeight: 600 }}>
            Dharti
          </strong>
          {subtitle && (
            <small style={{ fontSize: 10, letterSpacing: "0.12em", textTransform: "uppercase", opacity: 0.72 }}>
              {subtitle}
            </small>
          )}
        </span>
      )}
    </span>
  );
}
