"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { AcneCard } from "@/components/AcneCard";
import { Button, Card, Notice, Spinner } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { resultSpeech } from "@/lib/speech";
import { SEVERITY_LABEL, TRIAGE_STYLE } from "@/lib/triage";
import { consumeSpeakResult, getSpeaker, setupSpeaker, voiceEnabled, type VoiceEngine } from "@/lib/voice";
import type { CareItem, ScanResult } from "@/lib/types";

const CARE_SECTIONS: { key: keyof ScanResult["care_plan"]; title: string }[] = [
  { key: "first_aid", title: "Sơ cứu / chăm sóc ban đầu" },
  { key: "skin_care", title: "Chăm sóc da" },
  { key: "self_care", title: "Tự chăm sóc" },
  { key: "lifestyle", title: "Sinh hoạt" },
  { key: "nutrition", title: "Ăn uống" },
  { key: "sleep", title: "Ngủ nghỉ" },
];

export default function ResultPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [r, setR] = useState<ScanResult | null>(null);
  const [voice, setVoice] = useState<VoiceEngine | null>(null);
  const [speaking, setSpeaking] = useState(false);
  const [speakFailed, setSpeakFailed] = useState(false);

  async function readAloud(text: string) {
    setSpeaking(true);
    setSpeakFailed(false);
    const status = await getSpeaker().say(text);
    if (status === "failed") setSpeakFailed(true);
    window.setTimeout(() => setSpeaking(false), status === "ok" ? 1500 : 0);
  }

  useEffect(() => {
    setupSpeaker().then(setVoice);
    return () => getSpeaker().stop();
  }, []);

  // Vừa quét xong -> AI tự đọc kết quả (chỉ một lần; mở lại từ lịch sử thì không).
  useEffect(() => {
    if (!r || !voice || voice === "none") return;
    if (!consumeSpeakResult(id) || !voiceEnabled()) return;
    void readAloud(resultSpeech(r));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [r, voice, id]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.result(id).then(setR).catch((e) => setError(errorMessage(e)));
  }, [id]);

  async function remove() {
    if (!confirm("Xóa ngay kết quả này khỏi máy chủ? (Nếu không, kết quả tự xóa sau 30 phút.)")) return;
    try {
      await api.deleteScan(id);
      router.push("/");
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  if (error) return <Notice tone="error">{error}</Notice>;
  if (!r) return <Spinner label="Đang tải kết quả…" />;

  const style = TRIAGE_STYLE[r.triage.level];
  const srcIndex = new Map(r.sources.map((s, i) => [s.id, i + 1]));
  const cite = (item: CareItem) => item.source_ids.map((s) => `[${srcIndex.get(s)}]`).join("");
  const emergency = r.triage.level === "5";

  return (
    <div className="space-y-4">
      {/* 1. Hành động cần làm trước tiên */}
      <section className={`rounded-2xl border-2 bg-white p-5 dark:bg-slate-900 ${style.card}`} aria-labelledby="triage-h">
        <span className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-sm font-semibold ${style.badge}`}>
          <span aria-hidden>{style.icon}</span>{" "}
          {r.triage.normal ? r.triage.label : `Mức ${r.triage.level === "UNKNOWN" ? "?" : r.triage.level}: ${r.triage.label}`}
        </span>
        {r.observed_issue && (
          <p className="mt-3 rounded-xl bg-amber-50 px-3 py-2 text-amber-950 dark:bg-amber-950 dark:text-amber-100">
            <span className="block text-xs font-medium uppercase tracking-wide opacity-80">Dấu hiệu nhìn thấy trên ảnh</span>
            <span className="text-lg font-bold">{r.observed_issue}</span>
          </p>
        )}
        <h1 id="triage-h" className="mt-3 text-xl font-bold">{r.triage.action}</h1>
        {voice && voice !== "none" && (
          <button
            className="no-print mt-2 inline-flex min-h-10 items-center gap-1.5 rounded-xl border border-slate-300 px-3 text-sm font-medium hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
            onClick={async () => {
              if (speaking) {
                getSpeaker().stop();
                setSpeaking(false);
                return;
              }
              await readAloud(resultSpeech(r));
            }}
          >
            {speaking ? (voice === "ai" ? "■ Đang chuẩn bị / dừng" : "■ Dừng đọc") : "🔊 Đọc kết quả"}
          </button>
        )}
        {speakFailed && (
          <p className="no-print mt-2 text-xs text-amber-700 dark:text-amber-300" role="status">
            {getSpeaker().isLocal()
              ? "Chưa đọc được — trình duyệt có thể đang chặn tự phát âm thanh. Bấm “Đọc kết quả” để nghe."
              : "Chưa đọc được bằng giọng AI (dịch vụ miễn phí của Google đang bận hoặc hết lượt hôm nay). Bấm “Đọc kết quả” để thử lại, hoặc dùng trình duyệt Edge để có giọng tiếng Việt sẵn."}
          </p>
        )}
        {voice === "none" && (
          <p className="no-print mt-2 text-xs text-slate-500">
            Máy chủ chưa bật giọng đọc tiếng Việt và trình duyệt không có giọng tiếng Việt.
          </p>
        )}
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{r.triage.reason}</p>
        {emergency && (
          <a href="tel:115" className="mt-4 flex items-center justify-center rounded-xl bg-red-600 py-3.5 text-lg font-bold text-white">📞 Gọi 115</a>
        )}
        {r.follow_up && (
          <dl className="mt-4 grid grid-cols-2 gap-3 rounded-xl bg-slate-50 p-3 text-sm dark:bg-slate-800">
            <div><dt className="text-slate-500">Khi nào</dt><dd className="font-medium">{r.follow_up.timeframe}</dd></div>
            <div><dt className="text-slate-500">Chuyên khoa</dt><dd className="font-medium">{r.follow_up.specialty}</dd></div>
          </dl>
        )}
        {r.active_flags.length > 1 && (
          <ul className="mt-3 space-y-1 text-sm">
            {r.active_flags.map((f) => (
              <li key={f.code}><strong>{SEVERITY_LABEL[f.severity]}:</strong> {f.message}</li>
            ))}
          </ul>
        )}
      </section>

      {CARE_SECTIONS.filter((s) => s.key === "first_aid" && r.care_plan.first_aid.length).map((s) => (
        <CareCard key={s.key} title={s.title} items={r.care_plan[s.key]} cite={cite} />
      ))}

      {!emergency && (
        <>
          <Card>
            <h2 className="font-semibold">Dấu hiệu quan sát được — {r.region_label}</h2>
            <p className="text-xs text-slate-500">
              Chất lượng ảnh: {r.image_quality ? { adequate: "đạt", poor: "chưa tốt", unusable: "không dùng được" }[r.image_quality] : "không có ảnh"}
            </p>
            {r.acne && <div className="mt-2"><AcneCard acne={r.acne} /></div>}
            {r.findings.length ? (
              <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
                {r.findings.map((f, i) => <li key={i}>{f.description}{f.location ? ` — ${f.location}` : ""}</li>)}
              </ul>
            ) : (
              <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
                {r.limitations.find((l) => /AI/.test(l) && /(hết lượt|Không thể phân tích)/.test(l)) ??
                  "Không có mô tả dấu hiệu từ hình ảnh."}
              </p>
            )}
          </Card>

          {r.possible_conditions.length > 0 && (
            <Card>
              <h2 className="font-semibold">Khả năng tham khảo</h2>
              <p className="text-xs text-slate-500">Không phải chẩn đoán. Chỉ bác sĩ mới có thể xác nhận.</p>
              <ul className="mt-2 space-y-2 text-sm">
                {r.possible_conditions.map((c) => (
                  <li key={c.name}><strong>Có thể: {c.name}</strong> — {c.reason}</li>
                ))}
              </ul>
            </Card>
          )}

          {r.missing_information.length > 0 && (
            <Notice tone="warn">
              <strong>Thông tin còn thiếu:</strong> {r.missing_information.join(", ")}.{" "}
              <Link href={`/scan`} className="underline">Bắt đầu phiên mới</Link> để bổ sung, hoặc đi khám nếu bạn không chắc.
            </Notice>
          )}

          {CARE_SECTIONS.filter((s) => s.key !== "first_aid" && r.care_plan[s.key].length).map((s) => (
            <CareCard key={s.key} title={s.title} items={r.care_plan[s.key]} cite={cite} />
          ))}

          {r.medication_information.length > 0 && (
            <Card>
              <h2 className="font-semibold">Thông tin sản phẩm không kê đơn</h2>
              <p className="text-xs text-slate-500">Chỉ để tham khảo — ứng dụng không kê đơn.</p>
              {r.medication_information.map((m) => (
                <div key={m.text} className="mt-2 text-sm">
                  <p>{m.text} {m.source_ids.map((s) => `[${srcIndex.get(s)}]`).join("")}</p>
                  <p className="mt-1 text-amber-800 dark:text-amber-200">⚠ {m.caution}</p>
                </div>
              ))}
            </Card>
          )}
        </>
      )}

      {r.watch_for.length > 0 && (
        <Card>
          <h2 className="font-semibold">Đi khám nếu xuất hiện</h2>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">{r.watch_for.map((w) => <li key={w}>{w}</li>)}</ul>
        </Card>
      )}

      <Card>
        <h2 className="font-semibold">Nguồn tham khảo</h2>
        {!r.content_reviewed && (
          <p className="mt-1 inline-block rounded-md bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-900 dark:bg-amber-900 dark:text-amber-100">
            Bản nháp — chưa được chuyên gia y tế kiểm duyệt
          </p>
        )}
        {r.sources.length ? (
          <ol className="mt-2 space-y-1 text-sm">
            {r.sources.map((s, i) => (
              <li key={s.id}>
                [{i + 1}] <a href={s.url} target="_blank" rel="noopener noreferrer" className="text-brand-700 underline dark:text-brand-200">{s.publisher} — {s.title}</a>
              </li>
            ))}
          </ol>
        ) : (
          <p className="mt-2 text-sm text-slate-500">Không có nguồn phù hợp nên không đưa lời khuyên cụ thể.</p>
        )}
      </Card>

      <details className="rounded-2xl border border-slate-200 bg-white p-4 text-sm dark:border-slate-800 dark:bg-slate-900">
        <summary className="cursor-pointer font-semibold">Giới hạn của kết quả</summary>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-slate-600 dark:text-slate-400">{r.limitations.map((l) => <li key={l}>{l}</li>)}</ul>
        <p className="mt-2 text-xs text-slate-500">
          {new Date(r.generated_at + (r.generated_at.endsWith("Z") ? "" : "Z")).toLocaleString("vi-VN")} · {Object.entries(r.versions).map(([k, v]) => `${k}: ${v}`).join(" · ")}
        </p>
      </details>

      <div className="no-print grid gap-2 sm:grid-cols-3">
        <Button onClick={() => router.push("/scan")}>Kiểm tra mới</Button>
        <Button variant="secondary" onClick={() => window.print()}>🖨 In / lưu PDF cho bác sĩ</Button>
        <Button variant="ghost" className="text-red-600" onClick={remove}>Xóa ngay</Button>
      </div>
    </div>
  );
}

function CareCard({ title, items, cite }: { title: string; items: CareItem[]; cite: (i: CareItem) => string }) {
  return (
    <Card>
      <h2 className="font-semibold">{title}</h2>
      <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
        {items.map((i) => (
          <li key={i.text}>{i.text} <span className="text-xs text-slate-500">{cite(i)}</span></li>
        ))}
      </ul>
    </Card>
  );
}
