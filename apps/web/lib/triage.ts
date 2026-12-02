import type { TriageLevel } from "./types";

/** Màu chỉ hỗ trợ — luôn hiển thị kèm chữ (blueprint §7.1). */
export const TRIAGE_STYLE: Record<TriageLevel, { badge: string; card: string; icon: string }> = {
  "1": { badge: "bg-emerald-100 text-emerald-900 dark:bg-emerald-900/50 dark:text-emerald-100", card: "border-emerald-300 dark:border-emerald-700", icon: "✓" },
  "2": { badge: "bg-sky-100 text-sky-900 dark:bg-sky-900/50 dark:text-sky-100", card: "border-sky-300 dark:border-sky-700", icon: "👁" },
  "3": { badge: "bg-amber-100 text-amber-900 dark:bg-amber-900/50 dark:text-amber-100", card: "border-amber-400 dark:border-amber-600", icon: "🩺" },
  "4": { badge: "bg-orange-100 text-orange-900 dark:bg-orange-900/50 dark:text-orange-100", card: "border-orange-500", icon: "⚠" },
  "5": { badge: "bg-red-600 text-white", card: "border-red-600", icon: "🚨" },
  UNKNOWN: { badge: "bg-slate-200 text-slate-900 dark:bg-slate-700 dark:text-slate-100", card: "border-slate-400", icon: "?" },
};

export const SEVERITY_LABEL = { emergency: "Cấp cứu", urgent: "Khám khẩn", see_doctor: "Nên đi khám" } as const;
