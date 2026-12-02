"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useMemo, useRef, useState } from "react";
import { EmergencyPanel } from "@/components/EmergencyPanel";
import { Button, Card, Notice, Spinner } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import type { Question } from "@/lib/types";
import { dictationSupported, markSpeakResult, startDictation } from "@/lib/voice";

export default function QuestionnairePage() {
  return (
    <Suspense fallback={<Spinner label="Đang tải…" />}>
      <Questionnaire />
    </Suspense>
  );
}

function Questionnaire() {
  const router = useRouter();
  const scanId = useSearchParams().get("id");
  const [region, setRegion] = useState<string | null>(null);
  const [questions, setQuestions] = useState<Question[] | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [emergency, setEmergency] = useState<{ messages: string[]; selfHarm: boolean } | null>(null);
  const [dismissed, setDismissed] = useState<Set<string>>(new Set());
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const textTimer = useRef<number | undefined>(undefined);

  useEffect(() => {
    if (!scanId) return;
    (async () => {
      try {
        const scan = await api.getScan(scanId);
        if (scan.status === "completed" || scan.status === "emergency") {
          router.replace(`/results/${scanId}`);
          return;
        }
        setRegion(scan.region);
        const q = await api.questionnaire(scan.region);
        setQuestions(q.questions);
      } catch (e) {
        setError(errorMessage(e));
      }
    })();
  }, [scanId, router]);

  const redFlags = useMemo(() => questions?.filter((q) => q.red_flag) ?? [], [questions]);
  const others = useMemo(() => questions?.filter((q) => !q.red_flag) ?? [], [questions]);
  const missingEssential = questions?.filter((q) => q.essential && !answers[q.id]) ?? [];

  function triggerEmergency(messages: string[], selfHarm = false) {
    const fresh = messages.filter((m) => !dismissed.has(m));
    if (fresh.length) setEmergency({ messages: fresh, selfHarm });
  }

  function answer(q: Question, value: string) {
    const next = { ...answers, [q.id]: value };
    setAnswers(next);
    // Kiểm tra cục bộ ngay lập tức — không phụ thuộc mạng hay AI.
    const hit = q.flags.find((f) => f.when === value && f.severity === "emergency");
    if (hit) {
      triggerEmergency([hit.message]);
      if (scanId) void api.submitSymptoms(scanId, next).catch(() => {});
    }
  }

  function onText(q: Question, value: string) {
    setAnswers((a) => ({ ...a, [q.id]: value }));
    window.clearTimeout(textTimer.current);
    if (!region || value.trim().length < 4) return;
    textTimer.current = window.setTimeout(async () => {
      try {
        const r = await api.safetyCheck(region, {}, value);
        if (r.emergency) triggerEmergency(r.flags.filter((f) => f.severity === "emergency").map((f) => f.message), r.self_harm);
      } catch {
        /* kiểm tra lại khi gửi */
      }
    }, 600);
  }

  async function submit() {
    if (!scanId) return;
    setBusy(true);
    setError(null);
    try {
      const r = await api.submitSymptoms(scanId, answers);
      if (r.safety.emergency && !emergency) {
        triggerEmergency(r.safety.flags.filter((f) => f.severity === "emergency").map((f) => f.message), r.safety.self_harm);
      }
      await api.finalize(scanId);
      markSpeakResult(scanId);
      router.push(`/results/${scanId}`);
    } catch (e) {
      setError(errorMessage(e));
      setBusy(false);
    }
  }

  if (!scanId) return <Notice tone="error">Thiếu mã phiên quét. <Link href="/scan" className="underline">Bắt đầu lại</Link></Notice>;

  return (
    <div className="space-y-5">
      {emergency && (
        <EmergencyPanel
          messages={emergency.messages}
          selfHarm={emergency.selfHarm}
          onShowGuide={submit}
          onDismiss={() => {
            setDismissed((d) => new Set([...d, ...emergency.messages]));
            setEmergency(null);
          }}
        />
      )}

      <div>
        <h1 className="text-xl font-bold">Một vài câu hỏi</h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Không bắt buộc trả lời mọi câu, nhưng thiếu thông tin thiết yếu sẽ khiến kết quả không thể kết luận an toàn.
        </p>
      </div>

      {error && <Notice tone="error">{error}</Notice>}
      {!questions && !error && <Spinner label="Đang tải câu hỏi…" />}

      {questions && (
        <>
          <Card className="border-red-200 dark:border-red-900">
            <h2 className="font-semibold text-red-700 dark:text-red-300">1. Kiểm tra dấu hiệu nguy hiểm</h2>
            <div className="mt-3 space-y-4">
              {redFlags.map((q) => <QuestionField key={q.id} q={q} value={answers[q.id]} onAnswer={answer} onText={onText} />)}
            </div>
          </Card>
          <Card>
            <h2 className="font-semibold">2. Thông tin thêm</h2>
            <div className="mt-3 space-y-4">
              {others.map((q) => <QuestionField key={q.id} q={q} value={answers[q.id]} onAnswer={answer} onText={onText} />)}
            </div>
          </Card>

          {missingEssential.length > 0 && (
            <Notice tone="warn">
              Còn {missingEssential.length} câu thiết yếu chưa trả lời: {missingEssential.map((q) => q.short).join(", ")}.
            </Notice>
          )}

          <Button className="w-full" disabled={busy} onClick={submit}>
            {busy ? "Đang tổng hợp…" : "Xem kết quả"}
          </Button>
        </>
      )}
    </div>
  );
}

function QuestionField({
  q, value, onAnswer, onText,
}: {
  q: Question;
  value?: string;
  onAnswer: (q: Question, v: string) => void;
  onText: (q: Question, v: string) => void;
}) {
  if (q.type === "text") return <TextField q={q} value={value} onText={onText} />;
  return <ChoiceField q={q} value={value} onAnswer={onAnswer} />;
}

function TextField({ q, value, onText }: { q: Question; value?: string; onText: (q: Question, v: string) => void }) {
  const [canDictate, setCanDictate] = useState(false);
  const [listening, setListening] = useState(false);
  const [micError, setMicError] = useState<string | null>(null);
  const valueRef = useRef(value ?? "");
  const stopRef = useRef<() => void>(() => {});
  valueRef.current = value ?? "";

  useEffect(() => {
    setCanDictate(dictationSupported());
    return () => stopRef.current();
  }, []);

  function toggleDictation() {
    if (listening) {
      stopRef.current();
      return;
    }
    setMicError(null);
    setListening(true);
    stopRef.current = startDictation({
      onText: (t) => onText(q, valueRef.current ? `${valueRef.current} ${t}` : t),
      onError: (code) =>
        setMicError(code === "not-allowed" ? "Bạn chưa cho phép dùng micro." : "Không nhận được giọng nói, hãy thử lại."),
      onEnd: () => setListening(false),
    });
  }

  return (
    <div>
      <label className="block">
        <span className="font-medium">{q.text}</span>
        <textarea
          className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white p-3 text-base dark:border-slate-700 dark:bg-slate-950"
          rows={3}
          maxLength={2000}
          value={value ?? ""}
          onChange={(e) => onText(q, e.target.value)}
          placeholder="Ví dụ: xuất hiện sau khi đổi sữa rửa mặt…"
        />
      </label>
      {canDictate && (
        <div className="mt-2 space-y-1">
          <button
            type="button"
            onClick={toggleDictation}
            aria-pressed={listening}
            className={`min-h-11 rounded-xl border px-4 text-sm font-medium ${
              listening ? "border-red-500 bg-red-50 text-red-700 dark:bg-red-950 dark:text-red-200" : "border-slate-300 dark:border-slate-700"
            }`}
          >
            {listening ? "■ Dừng ghi âm" : "🎤 Nói thay vì gõ"}
          </button>
          <p className="text-xs text-slate-500">
            Nhận dạng giọng nói do trình duyệt thực hiện; một số trình duyệt gửi âm thanh tới máy chủ của nhà cung cấp trình duyệt. HealthLens không lưu âm thanh.
          </p>
          {micError && <p className="text-xs text-red-600">{micError}</p>}
        </div>
      )}
    </div>
  );
}

function ChoiceField({ q, value, onAnswer }: { q: Question; value?: string; onAnswer: (q: Question, v: string) => void }) {
  return (
    <fieldset>
      <legend className="font-medium">
        {q.text} {q.essential && <span className="text-xs font-normal text-slate-500">(thiết yếu)</span>}
      </legend>
      <div className="mt-2 flex flex-wrap gap-2">
        {q.options.map((o) => {
          const active = value === o.value;
          return (
            <button
              key={o.value}
              type="button"
              aria-pressed={active}
              onClick={() => onAnswer(q, o.value)}
              className={`min-h-11 rounded-xl border px-4 text-sm font-medium ${
                active
                  ? "border-brand-600 bg-brand-600 text-white"
                  : "border-slate-300 bg-white hover:border-brand-400 dark:border-slate-700 dark:bg-slate-950"
              }`}
            >
              {o.label}
            </button>
          );
        })}
      </div>
    </fieldset>
  );
}
