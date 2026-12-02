"use client";

import Link from "next/link";
import { useEffect, useRef } from "react";
import { emergencySpeech } from "@/lib/speech";
import { getSpeaker, setupSpeaker, voiceEnabled } from "@/lib/voice";

interface Props {
  messages: string[];
  selfHarm?: boolean;
  onShowGuide?: () => void;
  onDismiss?: () => void;
}

/** Cảnh báo khẩn toàn màn hình: độc lập với AI, không bị animation che (blueprint §7.3). */
export function EmergencyPanel({ messages, selfHarm, onShowGuide, onDismiss }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    ref.current?.focus();
    // Nếu người dùng đang bật giọng nói: đọc cảnh báo ngay.
    if (voiceEnabled()) setupSpeaker().then(() => getSpeaker().say(emergencySpeech(messages)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/60 p-4 sm:items-center" role="alertdialog" aria-modal="true" aria-labelledby="emg-title">
      <div ref={ref} tabIndex={-1} className="w-full max-w-md rounded-2xl bg-white p-5 shadow-2xl outline-none dark:bg-slate-900">
        <p className="text-sm font-semibold uppercase tracking-wide text-red-600">🚨 Dấu hiệu cần cấp cứu</p>
        <h2 id="emg-title" className="mt-1 text-xl font-bold">Hãy tìm trợ giúp y tế ngay</h2>
        <ul className="mt-3 space-y-2 text-sm">
          {messages.map((m) => (
            <li key={m} className="rounded-lg bg-red-50 p-2.5 text-red-900 dark:bg-red-950 dark:text-red-100">{m}</li>
          ))}
        </ul>
        {selfHarm && (
          <p className="mt-3 text-sm">
            Hãy nói chuyện với người bạn tin tưởng ngay bây giờ, hoặc đến cơ sở y tế gần nhất. Bạn xứng đáng được giúp đỡ.
          </p>
        )}
        <a
          href="tel:115"
          className="mt-4 flex w-full items-center justify-center gap-2 rounded-xl bg-red-600 py-3.5 text-lg font-bold text-white hover:bg-red-700"
        >
          📞 Gọi 115
        </a>
        <p className="mt-2 text-center text-xs text-slate-500">Không chờ kết quả từ ứng dụng. Quá trình quét đã dừng.</p>
        <div className="mt-4 grid gap-2">
          {onShowGuide && (
            <button onClick={onShowGuide} className="rounded-xl border border-slate-300 py-2.5 font-medium hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800">
              Xem hướng dẫn sơ cứu trong lúc chờ
            </button>
          )}
          <Link href="/medical-help" className="rounded-xl border border-slate-300 py-2.5 text-center font-medium hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800">
            Hướng dẫn tìm trợ giúp y tế
          </Link>
          {onDismiss && (
            <button onClick={onDismiss} className="py-2 text-sm text-slate-500 underline">
              Tôi đã chọn nhầm — quay lại
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
