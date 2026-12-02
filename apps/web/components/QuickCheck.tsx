"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { EmergencyPanel } from "@/components/EmergencyPanel";
import { Button, Card, Notice, Spinner } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import type { Question } from "@/lib/types";
import { markSpeakResult } from "@/lib/voice";

/**
 * Kiểm tra nhanh sau khi quét: một danh sách dấu hiệu nguy hiểm mà camera không thể thấy.
 * Thường chỉ cần một chạm "Không có dấu hiệu nào". Đánh dấu mục cấp cứu -> cảnh báo ngay.
 */
export function QuickCheck({ scanId, region, beforeSubmit }: { scanId: string; region: string; beforeSubmit?: () => void }) {
  const router = useRouter();
  const [questions, setQuestions] = useState<Question[] | null>(null);
  const [checked, setChecked] = useState<Set<string>>(new Set());
  const [emergency, setEmergency] = useState<string[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.questionnaire(region).then((r) => setQuestions(r.questions.filter((q) => q.red_flag))).catch((e) => setError(errorMessage(e)));
  }, [region]);

  function toggle(q: Question) {
    const next = new Set(checked);
    if (next.has(q.id)) next.delete(q.id);
    else {
      next.add(q.id);
      const hit = q.flags.find((f) => f.when === "yes" && f.severity === "emergency");
      if (hit) setEmergency([hit.message]);
    }
    setChecked(next);
  }

  async function submit() {
    if (!questions) return;
    setBusy(true);
    setError(null);
    beforeSubmit?.();
    try {
      const answers = Object.fromEntries(questions.map((q) => [q.id, checked.has(q.id) ? "yes" : "no"]));
      await api.submitSymptoms(scanId, answers);
      await api.finalize(scanId);
      markSpeakResult(scanId);
      router.push(`/results/${scanId}`);
    } catch (e) {
      setError(errorMessage(e));
      setBusy(false);
    }
  }

  return (
    <Card className="space-y-3">
      {emergency && <EmergencyPanel messages={emergency} onShowGuide={submit} onDismiss={() => setEmergency(null)} />}
      <div>
        <h2 className="font-semibold">Bạn có dấu hiệu nào dưới đây không?</h2>
        <p className="text-sm text-slate-600 dark:text-slate-400">Camera không thấy được những điều này. Chỉ đánh dấu nếu có.</p>
      </div>
      {error && <Notice tone="error">{error}</Notice>}
      {!questions && !error && <Spinner label="Đang tải…" />}
      {questions && (
        <>
          <ul className="space-y-2">
            {questions.map((q) => (
              <li key={q.id}>
                <label className={`flex min-h-12 cursor-pointer items-center gap-3 rounded-xl border p-3 text-sm ${
                  checked.has(q.id) ? "border-red-400 bg-red-50 dark:bg-red-950" : "border-slate-200 dark:border-slate-800"
                }`}>
                  <input type="checkbox" className="h-5 w-5 shrink-0 accent-red-600" checked={checked.has(q.id)} onChange={() => toggle(q)} />
                  {q.quick_label || q.short}
                </label>
              </li>
            ))}
          </ul>
          <Button className="w-full" disabled={busy} onClick={submit}>
            {busy ? "Đang tổng hợp…" : checked.size === 0 ? "Không có dấu hiệu nào — xem kết quả" : `Xem kết quả (${checked.size} dấu hiệu)`}
          </Button>
          <Link href={`/scan/questionnaire?id=${scanId}`} onClick={beforeSubmit} className="block text-center text-sm text-brand-700 underline dark:text-brand-200">
            Trả lời thêm vài câu để chính xác hơn (tuổi, thời gian, mức đau…)
          </Link>
        </>
      )}
    </Card>
  );
}
