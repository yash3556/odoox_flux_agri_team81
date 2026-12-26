import { useEffect, useRef, useState } from "react";

export default function CountUp({ value, format = (v) => v, duration = 450 }) {
  const target = Number(value);
  const isNumeric = Number.isFinite(target);
  const [display, setDisplay] = useState(isNumeric ? target : value);
  const hasAnimated = useRef(false);

  useEffect(() => {
    if (!isNumeric) {
      setDisplay(value);
      return;
    }
    const reduced =
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches;
    if (reduced || hasAnimated.current || target === 0) {
      setDisplay(target);
      hasAnimated.current = true;
      return;
    }
    hasAnimated.current = true;
    const start = performance.now();
    let frame = 0;
    const step = (now) => {
      const progress = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - progress, 3);
      setDisplay(Math.round(target * eased));
      if (progress < 1) frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [target, isNumeric, value, duration]);

  return <>{isNumeric ? format(display) : value}</>;
}
