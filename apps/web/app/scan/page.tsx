"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Button, Card, Notice, Spinner } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import type { Region } from "@/lib/types";

const ICONS: Record<string, string> = {
  face: "🙂", skin: "✋", wound: "🩹", eye: "👁", mouth: "👄", teeth: "🦷", scalp: "💇", nails: "💅", limbs: "🦵", mole: "⚫",
};

export default function ScanSetup() {
  const router = useRouter();
  const [regions, setRegions] = useState<Region[] | null>(null);
  const [region, setRegion] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  // null = chưa biết (máy chủ chưa trả lời) -> không hiện thông báo "chưa bật AI" sai.
  const [aiAvailable, setAiAvailable] = useState<boolean | null>(null);
  const [waking, setWaking] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    // Trả lời chậm = máy chủ miễn phí đang khởi động lại sau khi ngủ.
    const slow = setTimeout(() => setWaking(true), 4_000);
    api
      .waitForServer()
      .then(async (h) => {
        if (cancelled) return;
        setAiAvailable(h.vision_provider !== "mock");
        const r = await api.regions();
        if (!cancelled) setRegions(r);
      })
      .catch((e) => !cancelled && setError(errorMessage(e)))
      .finally(() => {
        clearTimeout(slow);
        if (!cancelled) setWaking(false);
      });
    return () => {
      cancelled = true;
      clearTimeout(slow);
    };
  }, []);

  async function start(mode: "camera" | "text") {
    if (!region) return;
    setBusy(true);
    setError(null);
    try {
      const scan = await api.createScan(region);
      router.push(mode === "camera" ? `/scan/live?id=${scan.id}` : `/scan/questionnaire?id=${scan.id}`);
    } catch (e) {
      setError(errorMessage(e));
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Bạn muốn kiểm tra vùng nào?</h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">Chọn một vùng. Các vùng khác sẽ mở sau khi được đánh giá an toàn riêng.</p>
      </div>

      {error && <Notice tone="error">{error}</Notice>}
      {!regions && !error && (
        <Spinner label={waking ? "Máy chủ đang khởi động, có thể mất 30–60 giây… Vui lòng giữ trang này." : "Đang tải…"} />
      )}
      {regions?.find((r) => r.id === region)?.experimental && (
        <Notice tone="warn">
          Vùng này đang <strong>thử nghiệm</strong>: quy tắc an toàn và nội dung chưa được chuyên gia đánh giá riêng.
          Kết quả chỉ để tham khảo — nếu lo lắng, hãy đi khám {regions.find((r) => r.id === region)?.specialty.toLowerCase()}.
        </Notice>
      )}

      {regions && (
        <div role="radiogroup" aria-label="Vùng cơ thể" className="grid grid-cols-2 gap-3 sm:grid-cols-3">
          {regions.map((r) => {
            const selected = region === r.id;
            return (
              <button
                key={r.id}
                role="radio"
                aria-checked={selected}
                disabled={!r.enabled}
                onClick={() => setRegion(r.id)}
                title={r.disabled_reason ?? undefined}
                className={`rounded-2xl border-2 p-3 text-left transition-colors ${
                  selected
                    ? "border-brand-600 bg-brand-50 dark:bg-brand-900/40"
                    : "border-slate-200 bg-white hover:border-brand-300 dark:border-slate-800 dark:bg-slate-900"
                } disabled:cursor-not-allowed disabled:opacity-50`}
              >
                <span className="text-2xl" aria-hidden>{ICONS[r.id] ?? "•"}</span>
                <span className="mt-1 block font-medium">{r.label}</span>
                <span className="block text-xs text-slate-500">{r.enabled ? r.specialty : "Sắp có"}</span>
                {r.experimental && (
                  <span className="mt-1 inline-block rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-medium text-amber-900 dark:bg-amber-900 dark:text-amber-100">
                    Thử nghiệm
                  </span>
                )}
              </button>
            );
          })}
        </div>
      )}

      <Card className="space-y-2">
        {aiAvailable === false && (
          <Notice>Máy chủ demo chưa bật AI nhận diện — ứng dụng chỉ kiểm tra chất lượng ảnh và đánh giá theo dấu hiệu bạn chọn.</Notice>
        )}
        <p className="text-xs text-slate-500">
          Bấm “Bật camera” nghĩa là bạn đồng ý dùng camera cho lần quét này.
          {aiAvailable && " Khung hình rõ nhất sẽ được gửi tới AI của Google (Gemini) để nhận diện dấu hiệu nhìn thấy."}{" "}
          <strong>Ứng dụng không lưu dữ liệu</strong>: ảnh không bao giờ được giữ lại, kết quả chỉ nằm tạm trong bộ nhớ
          máy chủ và tự xóa sau 30 phút.
        </p>
      </Card>

      <div className="sticky bottom-0 z-20 -mx-4 grid gap-2 border-t border-slate-200 bg-slate-50/95 px-4 pt-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] backdrop-blur sm:mx-0 sm:grid-cols-2 sm:rounded-2xl sm:border dark:border-slate-800 dark:bg-slate-950/95">
        <Button disabled={!region || busy} onClick={() => start("camera")}>
          📷 Bật camera và quét
        </Button>
        <Button variant="secondary" disabled={!region || busy} onClick={() => start("text")}>
          ⌨️ Chỉ trả lời câu hỏi
        </Button>
      </div>
    </div>
  );
}
