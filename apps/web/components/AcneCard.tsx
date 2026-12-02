export interface AcneInfo {
  types: string[];
  locations: string[];
  severity: string | null;
  note: string;
}

/** Thẻ mô tả mụn nhìn thấy. Mức độ chỉ là ước lượng tham khảo — không cho điểm, không đếm. */
export function AcneCard({ acne, compact = false }: { acne: AcneInfo; compact?: boolean }) {
  const sevStyle =
    acne.severity === "Nặng"
      ? "bg-amber-100 text-amber-900 dark:bg-amber-900 dark:text-amber-100"
      : acne.severity === "Vừa"
        ? "bg-sky-100 text-sky-900 dark:bg-sky-900 dark:text-sky-100"
        : "bg-emerald-100 text-emerald-900 dark:bg-emerald-900 dark:text-emerald-100";
  return (
    <div className="rounded-xl border border-slate-200 p-3 text-sm dark:border-slate-700">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-semibold">Mụn nhìn thấy</p>
        {acne.severity && (
          <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${sevStyle}`}>Mức độ ước lượng: {acne.severity}</span>
        )}
      </div>
      <ul className="mt-2 flex flex-wrap gap-1.5">
        {acne.types.map((t) => (
          <li key={t} className="rounded-full bg-slate-100 px-2.5 py-1 text-xs dark:bg-slate-800">{t}</li>
        ))}
      </ul>
      {acne.locations.length > 0 && <p className="mt-2">Vị trí: {acne.locations.join(", ")}</p>}
      {!compact && <p className="mt-1 text-xs text-slate-500">{acne.note}</p>}
    </div>
  );
}
