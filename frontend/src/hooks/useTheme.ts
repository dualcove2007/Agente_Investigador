import { useEffect, useState } from "react";

type Theme = "light" | "dark";

function actual(): Theme {
  return document.documentElement.classList.contains("dark") ? "dark" : "light";
}

function inicial(): Theme {
  try {
    const t = localStorage.getItem("theme");
    if (t === "light" || t === "dark") return t;
  } catch { /* ignorar */ }
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function aplicar(t: Theme) {
  document.documentElement.classList.toggle("dark", t === "dark");
  try { localStorage.setItem("theme", t); } catch { /* ignorar */ }
  window.dispatchEvent(new Event("themechange"));
}

/** Varios botones pueden usar el hook y se mantienen sincronizados. */
export function useTheme() {
  const [theme, setTheme] = useState<Theme>(inicial);

  useEffect(() => {
    const sync = () => setTheme(actual());
    window.addEventListener("themechange", sync);
    aplicar(inicial());
    return () => window.removeEventListener("themechange", sync);
  }, []);

  return { theme, toggle: () => aplicar(actual() === "dark" ? "light" : "dark") };
}
