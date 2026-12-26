import { useState } from "react";
import { useTranslation } from "react-i18next";

import { formatMoney } from "../i18n/format";
import { tEnum } from "../i18n/helpers";
import { Card } from "./ui";

const PALETTE = [
  "var(--chart-1)",
  "var(--chart-2)",
  "var(--chart-3)",
  "var(--chart-4)",
  "var(--chart-5)",
  "var(--chart-6)",
  "var(--chart-7)",
];

function shortMoney(paise) {
  const rs = (paise || 0) / 100;
  const abs = Math.abs(rs);
  const sign = rs < 0 ? "-" : "";
  if (abs >= 100_000) return `${sign}₹${(abs / 100_000).toFixed(abs >= 1_000_000 ? 1 : 2)}L`;
  if (abs >= 1_000) return `${sign}₹${(abs / 1_000).toFixed(abs >= 10_000 ? 0 : 1)}k`;
  return `${sign}₹${Math.round(abs)}`;
}

export function DonutChart({ title, subtitle, items = [] }) {
  const { t } = useTranslation();
  const [hoverIdx, setHoverIdx] = useState(-1);
  const total = items.reduce((sum, item) => sum + Number(item.value || 0), 0);
  const radius = 52;
  const circumference = 2 * Math.PI * radius;
  let offset = 0;
  const labelOf = (item) => tEnum(t, item.key || item.label) || item.label;

  return (
    <Card className="chart-card">
      <div className="chart-card__head"><div><h3>{title}</h3>{subtitle && <p>{subtitle}</p>}</div></div>
      {total === 0 ? <p className="chart-empty">{t("charts.noData")}</p> : (
        <div className="donut-wrap">
          <svg viewBox="0 0 140 140" className="donut-svg" role="img" aria-label={title}>
            <circle cx="70" cy="70" r={radius} fill="none" stroke="var(--chart-track)" strokeWidth="18" />
            {items.map((item, idx) => {
              const frac = Number(item.value || 0) / total;
              const dash = frac * circumference;
              const dashOffset = -offset;
              offset += dash;
              return (
                <circle
                  key={item.key || item.label} cx="70" cy="70" r={radius} fill="none"
                  stroke={PALETTE[idx % PALETTE.length]} strokeWidth={hoverIdx === idx ? 22 : 18}
                  strokeDasharray={`${Math.max(dash - 1.5, 0.5)} ${circumference}`} strokeDashoffset={dashOffset}
                  transform="rotate(-90 70 70)" style={{ transition: "stroke-width .2s ease", cursor: "pointer" }}
                  onMouseEnter={() => setHoverIdx(idx)} onMouseLeave={() => setHoverIdx(-1)}
                >
                  <title>{`${labelOf(item)}: ${item.value} (${Math.round(frac * 100)}%)`}</title>
                </circle>
              );
            })}
            <text x="70" y="67" textAnchor="middle" className="donut-total">{hoverIdx >= 0 ? items[hoverIdx].value : total}</text>
            <text x="70" y="83" textAnchor="middle" className="donut-caption">{hoverIdx >= 0 ? labelOf(items[hoverIdx]).slice(0, 12) : t("charts.total")}</text>
          </svg>
          <ul className="chart-legend">
            {items.map((item, idx) => (
              <li key={item.key || item.label} className={hoverIdx === idx ? "is-active" : ""} onMouseEnter={() => setHoverIdx(idx)} onMouseLeave={() => setHoverIdx(-1)}>
                <span className="legend-dot" style={{ background: PALETTE[idx % PALETTE.length] }} />
                <span className="legend-label">{labelOf(item)}</span>
                <small className="legend-pct">{Math.round((Number(item.value || 0) / total) * 100)}%</small>
                <strong>{item.value}</strong>
              </li>
            ))}
          </ul>
        </div>
      )}
    </Card>
  );
}

export function HorizontalBarChart({ title, subtitle, items = [], formatValue = (v) => v, showShare = false }) {
  const { t } = useTranslation();
  const max = Math.max(1, ...items.map((i) => Math.abs(Number(i.value || 0))));
  const sum = items.reduce((acc, i) => acc + Math.max(0, Number(i.value || 0)), 0);
  const labelOf = (item) => (item.key ? tEnum(t, item.key) : item.label) || item.label;

  return (
    <Card className="chart-card">
      <div className="chart-card__head"><div><h3>{title}</h3>{subtitle && <p>{subtitle}</p>}</div></div>
      {items.length === 0 ? <p className="chart-empty">{t("charts.noData")}</p> : (
        <div className="hbar-list">
          {items.map((item, idx) => {
            const val = Number(item.value || 0);
            const pct = Math.max(val > 0 ? 5 : 0, Math.round((Math.abs(val) / max) * 100));
            const share = sum > 0 ? ((Math.max(0, val) / sum) * 100).toFixed(1) : null;
            const color = val < 0 ? "var(--chart-neg)" : PALETTE[idx % PALETTE.length];
            const text = labelOf(item);
            return (
              <div className="hbar-row" key={item.key || item.label}>
                <div className="hbar-meta">
                  <span className="hbar-label">{text}</span>
                  <span>{showShare && share !== null && <small className="hbar-share">{share}%</small>}<strong>{formatValue(val)}</strong></span>
                </div>
                <div className="hbar-track"><div className="hbar-fill" style={{ width: `${pct}%`, background: color }} title={`${text}: ${formatValue(val)}`} /></div>
              </div>
            );
          })}
        </div>
      )}
    </Card>
  );
}

export function SubsidyPipelineChart({ applied = 0, approved = 0, received = 0, pending = 0 }) {
  const { t, i18n } = useTranslation();
  const base = Math.max(1, applied, approved, received);
  const stages = [
    { key: "applied", label: t("charts.stageApplied"), value: applied, color: "var(--chart-1)" },
    { key: "approved", label: t("charts.stageApproved"), value: approved, color: "var(--chart-2)" },
    { key: "received", label: t("charts.stageReceived"), value: received, color: "var(--chart-6)" },
    { key: "pending", label: t("charts.stagePending"), value: pending, color: "var(--chart-3)" },
  ];
  const hasAny = applied > 0 || approved > 0 || received > 0;
  return (
    <Card className="chart-card">
      <div className="chart-card__head"><div><h3>{t("charts.subsidyPipeline")}</h3><p>{t("charts.subsidyPipelineSub")}</p></div></div>
      {!hasAny ? <p className="chart-empty">{t("charts.noSubsidies")}</p> : (
        <div className="hbar-list">
          {stages.map((s) => (
            <div className="hbar-row" key={s.key}>
              <div className="hbar-meta"><span className="hbar-label">{s.label}</span><strong>{formatMoney(s.value, { lang: i18n.language })}</strong></div>
              <div className="hbar-track"><div className="hbar-fill" style={{ width: `${s.value > 0 ? Math.max(6, Math.round((s.value / base) * 100)) : 0}%`, background: s.color }} /></div>
            </div>
          ))}
        </div>
      )}
    </Card>
  );
}

export function MonthlyBarChart({ title, subtitle, data = [] }) {
  const { t, i18n } = useTranslation();
  const [activeMonth, setActiveMonth] = useState(null);
  const rawMax = Math.max(0, ...data.flatMap((d) => [Number(d.revenue_paise || 0), Number(d.collected_paise || 0), Number(d.expense_paise || 0)]));
  const maxVal = rawMax > 0 ? rawMax * 1.15 : 100;
  const ticks = [1, 0.75, 0.5, 0.25, 0].map((f) => Math.round(maxVal * f));
  const series = [
    { key: "revenue_paise", label: t("charts.billed"), color: "var(--chart-1)" },
    { key: "collected_paise", label: t("charts.cashIn"), color: "var(--chart-2)" },
    { key: "expense_paise", label: t("charts.expenses"), color: "var(--chart-3)" },
  ];
  const focused = data.find((d) => d.month === activeMonth) || data[data.length - 1];
  const money = (p) => formatMoney(p, { lang: i18n.language });

  return (
    <Card className="chart-card chart-card--wide">
      <div className="chart-card__head">
        <div><h3>{title}</h3>{subtitle && <p>{subtitle}</p>}</div>
        <div className="bar-legend">{series.map((s) => <span key={s.key}><i style={{ background: s.color }} /> {s.label}</span>)}</div>
      </div>
      {data.length === 0 ? <p className="chart-empty">{t("charts.noMonthlyData")}</p> : (
        <>
          <div className="bar-chart-shell">
            <div className="bar-yaxis" aria-hidden="true">{ticks.map((tk, i) => <span key={i}>{shortMoney(tk)}</span>)}</div>
            <div className="bar-plot">
              <div className="bar-gridlines" aria-hidden="true">{ticks.map((_, i) => <div key={i} />)}</div>
              <div className="bar-chart">
                {data.map((row) => (
                  <div className={`bar-group ${activeMonth === row.month ? "is-active" : ""}`} key={row.month} onMouseEnter={() => setActiveMonth(row.month)} onMouseLeave={() => setActiveMonth(null)}>
                    <div className="bar-cols">
                      {series.map((s) => {
                        const val = Number(row[s.key] || 0);
                        const pct = val > 0 ? Math.max(4, Math.round((val / maxVal) * 100)) : 2;
                        return (
                          <div className="bar-slot" key={s.key}>
                            <span className={`bar-val ${val === 0 ? "is-zero" : ""}`}>{shortMoney(val)}</span>
                            <div className={`bar-col ${val === 0 ? "is-zero" : ""}`} style={{ height: `${pct}%`, background: val > 0 ? s.color : "var(--chart-track)" }} title={`${row.month} · ${s.label}: ${money(val)}`} />
                          </div>
                        );
                      })}
                    </div>
                    <span className="bar-label">{row.month}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
          {focused && (
            <div className="bar-summary-strip">
              <span><strong>{focused.month}</strong></span>
              <span>{t("charts.billed")}: <strong style={{ color: "var(--chart-1)" }}>{money(focused.revenue_paise)}</strong></span>
              <span>{t("charts.cashIn")}: <strong style={{ color: "var(--chart-2)" }}>{money(focused.collected_paise)}</strong></span>
              <span>{t("charts.expenses")}: <strong style={{ color: "var(--chart-3)" }}>{money(focused.expense_paise)}</strong></span>
              <span>
                {t("charts.net")}:{" "}
                <strong style={{ color: (focused.revenue_paise || 0) - (focused.expense_paise || 0) >= 0 ? "var(--chart-1)" : "var(--chart-neg)" }}>
                  {money((focused.revenue_paise || 0) - (focused.expense_paise || 0))}
                </strong>
              </span>
            </div>
          )}
        </>
      )}
    </Card>
  );
}
