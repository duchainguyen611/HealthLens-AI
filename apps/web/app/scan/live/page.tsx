"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useRef, useState } from "react";
import { AcneCard } from "@/components/AcneCard";
import { QuickCheck } from "@/components/QuickCheck";
import { Button, Card, Notice, Spinner } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { checkFace, faceHint, loadFaceDetector, type FaceCheck } from "@/lib/faceDetector";
import { FrameSelector, judge, laplacianVariance, meanAbsDiff, meanBrightness, toGray, type QualityVerdict } from "@/lib/quality";
import type { FrameResponse, Region } from "@/lib/types";
import { frameSpeech, mismatchSpeech } from "@/lib/speech";
import { getSpeaker, setVoiceEnabled, setupSpeaker, voiceEnabled, type VoiceEngine } from "@/lib/voice";
import type { FaceDetector } from "@mediapipe/tasks-vision";


const SAMPLE_W = 160;
const SAMPLE_H = 120;
const MAX_CAPTURE_SIDE = 1280;

/** Lý do AI không phân tích được ảnh (hết lượt miễn phí, dịch vụ bận…) — máy chủ gửi trong limitations. */
function aiProblem(f: FrameResponse["frame"]): string | null {
  return f.limitations.find((l) => /AI/.test(l) && /(hết lượt|Không thể phân tích)/.test(l)) ?? null;
}
const TICK_MS = 250;
const MAX_FRAMES = 5;
// Sau khi bị từ chối vì sai vùng, chờ một chút để người dùng chỉnh lại trước khi tự quét tiếp.
const REJECT_COOLDOWN_MS = 3500;

type CamState = "idle" | "starting" | "live" | "paused" | "error";
type Phase = "aiming" | "sending" | "done";

export default function LivePage() {
  return (
    <Suspense fallback={<Spinner label="Đang tải…" />}>
      <LiveScanner />
    </Suspense>
  );
}

function cameraErrorMessage(e: unknown): string {
  const name = (e as { name?: string })?.name;
  switch (name) {
    case "NotAllowedError":
    case "SecurityError":
      return "Bạn chưa cho phép dùng camera. Hãy bật quyền camera cho trang này trong cài đặt trình duyệt, hoặc chuyển sang trả lời câu hỏi.";
    case "NotFoundError":
    case "OverconstrainedError":
      return "Không tìm thấy camera phù hợp trên thiết bị.";
    case "NotReadableError":
      return "Camera đang được ứng dụng khác sử dụng. Hãy đóng ứng dụng đó rồi thử lại.";
    default:
      return "Không thể bật camera. Hãy thử lại hoặc chuyển sang trả lời câu hỏi.";
  }
}

function LiveScanner() {
  const router = useRouter();
  const scanId = useSearchParams().get("id");

  const videoRef = useRef<HTMLVideoElement>(null);
  const sampleRef = useRef<HTMLCanvasElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const prevGray = useRef<Float32Array | null>(null);
  const selector = useRef(new FrameSelector<HTMLCanvasElement>(1200));

  const [region, setRegion] = useState<Region | null>(null);
  const regionRef = useRef<Region | null>(null);
  regionRef.current = region;
  const [camState, setCamState] = useState<CamState>("idle");
  const [camError, setCamError] = useState<string | null>(null);
  const [facing, setFacing] = useState<"user" | "environment">("environment");
  const [verdict, setVerdict] = useState<QualityVerdict | null>(null);
  const [phase, setPhase] = useState<Phase>("aiming");
  const [auto, setAuto] = useState(true);
  const [frame, setFrame] = useState<FrameResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  // Thông báo "ảnh không hợp lệ" khi quét sai vùng (AI xác định hoặc bộ định vị khuôn mặt không thấy mặt).
  const [rejected, setRejected] = useState<{ subject: string | null } | null>(null);
  const lastRejectAt = useRef(0);
  const [face, setFace] = useState<FaceCheck | null>(null);
  const [detectorState, setDetectorState] = useState<"off" | "loading" | "ready" | "unavailable">("off");
  const detectorRef = useRef<FaceDetector | null>(null);
  const [voiceOn, setVoiceOn] = useState(false);
  const voiceOnRef = useRef(false);
  voiceOnRef.current = voiceOn;
  const [voiceEngine, setVoiceEngine] = useState<VoiceEngine | null>(null);
  const [speech, setSpeech] = useState<"idle" | "preparing" | "ok" | "failed">("idle");

  const speakFrame = useCallback(async (f: FrameResponse["frame"]) => {
    setSpeech("preparing");
    const status = await getSpeaker().say(frameSpeech(f));
    if (status !== "superseded") setSpeech(status === "ok" ? "ok" : "failed");
  }, []);
  const speaker = getSpeaker();

  useEffect(() => {
    setVoiceOn(voiceEnabled());
    setupSpeaker().then(setVoiceEngine);
    return () => getSpeaker().stop();
  }, []);

  function toggleVoice() {
    const next = !voiceOn;
    setVoiceOn(next);
    setVoiceEnabled(next);
    if (next) speaker.hint("Đã bật hướng dẫn bằng giọng nói tiếng Việt.", 0);
    else speaker.stop();
  }

  // Vùng khuôn mặt: tải bộ định vị cục bộ (MediaPipe). Lỗi tải -> tiếp tục không có nó.
  const detectorLoading = useRef(false);
  // Cận cảnh (soi mụn sát má/trán): không yêu cầu thấy toàn bộ khuôn mặt.
  const [closeUp, setCloseUp] = useState(false);
  const closeUpRef = useRef(false);
  closeUpRef.current = closeUp;
  useEffect(() => {
    if (region?.id !== "face") return;
    setDetectorState("loading");
    detectorLoading.current = true;
    loadFaceDetector().then((d) => {
      detectorRef.current = d;
      detectorLoading.current = false;
      setDetectorState(d ? "ready" : "unavailable");
    });
  }, [region?.id]);

  // Mỗi lần bật/tắt camera tăng "thế hệ"; yêu cầu cũ hoàn tất muộn sẽ tự hủy thay vì ghi đè trạng thái.
  const camGen = useRef(0);

  const stopTracks = useCallback(() => {
    camGen.current++;
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
  }, []);

  const startCamera = useCallback(
    async (mode: "user" | "environment") => {
      setCamError(null);
      if (typeof window !== "undefined" && !window.isSecureContext) {
        setCamState("error");
        setCamError("Camera chỉ hoạt động trên HTTPS hoặc localhost.");
        return;
      }
      if (!navigator.mediaDevices?.getUserMedia) {
        setCamState("error");
        setCamError("Trình duyệt này không hỗ trợ camera trực tiếp.");
        return;
      }
      setCamState("starting");
      stopTracks();
      const gen = camGen.current;
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: { ideal: mode }, width: { ideal: 1920 }, height: { ideal: 1080 } },
          audio: false,
        });
        if (gen !== camGen.current) {
          stream.getTracks().forEach((t) => t.stop());
          return;
        }
        streamRef.current = stream;
        stream.getVideoTracks()[0]?.addEventListener("ended", () => {
          setCamState("error");
          setCamError("Mất kết nối camera.");
        });
        const video = videoRef.current!;
        video.srcObject = stream;
        await video.play();
        if (gen !== camGen.current) return;
        prevGray.current = null;
        setCamState("live");
      } catch (e) {
        if (gen !== camGen.current) return; // yêu cầu đã bị thay thế — không phải lỗi thật
        stopTracks();
        setCamState("error");
        setCamError(cameraErrorMessage(e));
      }
    },
    [stopTracks],
  );

  // Tải thông tin vùng; camera trước cho khuôn mặt, camera sau cho vùng khác.
  useEffect(() => {
    if (!scanId) return;
    (async () => {
      try {
        const [scan, regions] = await Promise.all([api.getScan(scanId), api.regions()]);
        const r = regions.find((x) => x.id === scan.region) ?? null;
        setRegion(r);
        const mode = r?.camera ?? (scan.region === "face" ? "user" : "environment");
        setFacing(mode);
        await startCamera(mode);
      } catch (e) {
        setError(errorMessage(e));
      }
    })();
    return stopTracks;
  }, [scanId, startCamera, stopTracks]);

  // Tạm dừng camera khi chuyển tab để không quay ngầm.
  useEffect(() => {
    const onVis = () => {
      if (document.hidden && streamRef.current) {
        stopTracks();
        setCamState("paused");
      }
    };
    document.addEventListener("visibilitychange", onVis);
    return () => document.removeEventListener("visibilitychange", onVis);
  }, [stopTracks]);

  const captureFull = useCallback((): HTMLCanvasElement => {
    const video = videoRef.current!;
    const scale = Math.min(1, MAX_CAPTURE_SIDE / Math.max(video.videoWidth, video.videoHeight));
    const c = document.createElement("canvas");
    c.width = Math.round(video.videoWidth * scale);
    c.height = Math.round(video.videoHeight * scale);
    // Không chỉnh màu/bộ lọc để tránh sai lệch tổn thương.
    c.getContext("2d")!.drawImage(video, 0, 0, c.width, c.height);
    return c;
  }, []);

  const send = useCallback(
    async (canvas: HTMLCanvasElement) => {
      if (!scanId) return;
      setPhase("sending");
      setError(null);
      try {
        const blob = await new Promise<Blob>((res, rej) =>
          canvas.toBlob((b) => (b ? res(b) : rej(new Error("encode"))), "image/jpeg", 0.9),
        );
        const r = await api.uploadFrame(scanId, blob);
        if (r.frame.region_match === false) {
          // Sai vùng: bỏ khung hình, báo không hợp lệ và quay lại quét.
          lastRejectAt.current = Date.now();
          setRejected({ subject: r.frame.detected_subject });
          if (voiceOnRef.current && regionRef.current) {
            void getSpeaker().say(mismatchSpeech(regionRef.current.label, r.frame.detected_subject));
          }
          setPhase("aiming");
          return;
        }
        setRejected(null);
        setFrame(r);
        // AI "nói" kết quả nhận diện (đọc nguyên văn nội dung đã lọc an toàn).
        if (voiceOnRef.current) void speakFrame(r.frame);
        else setSpeech("idle");
        setPhase("done");
      } catch (e) {
        setError(errorMessage(e));
        setPhase("aiming");
      }
    },
    [scanId, speakFrame],
  );

  // Vòng lặp kiểm tra chất lượng cục bộ (~4 lần/giây). Không gửi frame nào ra ngoài ở bước này.
  useEffect(() => {
    if (camState !== "live" || phase !== "aiming") return;
    if (!sampleRef.current) {
      sampleRef.current = document.createElement("canvas");
      sampleRef.current.width = SAMPLE_W;
      sampleRef.current.height = SAMPLE_H;
    }
    const ctx = sampleRef.current.getContext("2d", { willReadFrequently: true })!;
    const timer = window.setInterval(() => {
      const video = videoRef.current;
      if (!video || video.readyState < 2) return;
      ctx.drawImage(video, 0, 0, SAMPLE_W, SAMPLE_H);
      const gray = toGray(ctx.getImageData(0, 0, SAMPLE_W, SAMPLE_H).data, SAMPLE_W, SAMPLE_H);
      const metrics = {
        brightness: meanBrightness(gray),
        sharpness: laplacianVariance(gray, SAMPLE_W, SAMPLE_H),
        motion: meanAbsDiff(gray, prevGray.current),
      };
      prevGray.current = gray;
      const v = judge(metrics);
      let fc: FaceCheck | null = null;
      if (detectorRef.current) {
        try {
          fc = checkFace(detectorRef.current, video, performance.now());
        } catch {
          fc = null;
        }
      }
      setFace(fc);
      // Chờ bộ định vị tải xong để không tự gửi khung hình chưa kiểm tra vị trí mặt.
      const fHint = closeUpRef.current ? null : detectorLoading.current ? "Đang chuẩn bị bộ định vị khuôn mặt…" : faceHint(fc);
      const ok = v.ok && !fHint;
      setVerdict({ ...v, ok, hint: fHint ?? v.hint });
      if (voiceOn) speaker.hint(fHint ?? v.hint);
      const cooling = Date.now() - lastRejectAt.current < REJECT_COOLDOWN_MS;
      if (auto && selector.current.push(performance.now(), ok && !cooling, metrics.sharpness, captureFull)) {
        const best = selector.current.take();
        if (best) {
          if (voiceOn) speaker.hint("Đã chọn khung hình, đang phân tích.", 0);
          void send(best);
        }
      }
    }, TICK_MS);
    return () => window.clearInterval(timer);
  }, [camState, phase, auto, voiceOn, captureFull, send, speaker]);

  async function stopScan() {
    stopTracks();
    if (scanId) await api.stop(scanId).catch(() => {});
    router.push("/");
  }

  function goQuestions() {
    stopTracks();
    router.push(`/scan/questionnaire?id=${scanId}`);
  }

  if (!scanId) return <Notice tone="error">Thiếu mã phiên quét. <Link href="/scan" className="underline">Bắt đầu lại</Link></Notice>;

  const framesUsed = frame?.scan.frames_analyzed ?? 0;
  const isFace = region?.id === "face";

  return (
    <div className="space-y-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold">Quét: {region?.label ?? "…"}</h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">{region?.guidance}</p>
        </div>
        <Link href="/medical-help" className="shrink-0 text-sm font-semibold text-red-600 underline">Khẩn cấp?</Link>
      </div>

      {error && <Notice tone="error">{error}</Notice>}
      {rejected && phase !== "done" && (
        <div role="alert" className="flex items-start justify-between gap-3 rounded-xl border-2 border-red-400 bg-red-50 p-3 text-red-900 dark:bg-red-950 dark:text-red-100">
          <p className="text-sm">
            <strong className="block text-base">⚠ Ảnh không hợp lệ</strong>
            Đây không phải {region?.label.toLowerCase() ?? "vùng đã chọn"}
            {rejected.subject ? ` (ảnh có vẻ là: ${rejected.subject})` : ""}. Hãy đưa đúng vùng vào khung —
            {auto ? " ứng dụng sẽ tự quét lại." : " rồi bấm “Phân tích khung này”."}
          </p>
          <button className="text-xl leading-none" aria-label="Đóng thông báo" onClick={() => setRejected(null)}>×</button>
        </div>
      )}

      <div className="relative overflow-hidden rounded-3xl bg-black aspect-[3/4] sm:aspect-video">
        <video
          ref={videoRef}
          playsInline
          muted
          className={`h-full w-full object-cover ${facing === "user" ? "-scale-x-100" : ""}`}
          aria-label="Hình ảnh camera trực tiếp"
        />

        {camState === "live" && phase !== "done" && (
          <>
            <div
              aria-hidden
              className={`pointer-events-none absolute inset-[12%] border-2 border-dashed ${
                verdict?.ok ? "border-brand-400" : "border-white/70"
              } ${isFace ? "rounded-[50%]" : "rounded-3xl"}`}
            />
            {/* Hiệu ứng thuần giao diện — không đại diện cho việc đo lường. */}
            {phase === "aiming" && (
              <div aria-hidden className="scanline pointer-events-none absolute inset-x-[12%] top-[12%] h-0.5 bg-brand-400/80 shadow-[0_0_12px_2px] shadow-brand-400/60 [--scan-h:300px]" />
            )}
          </>
        )}

        <div className="absolute inset-x-0 top-0 flex flex-wrap gap-1.5 p-3 text-xs font-medium">
          <span className="rounded-full bg-black/60 px-2.5 py-1 text-white">
            {camState === "live" ? "● Camera đang bật" : camState === "starting" ? "Đang bật camera…" : "Camera tắt"}
          </span>
          <span className="rounded-full bg-black/60 px-2.5 py-1 text-white">Micro: không dùng</span>
          {detectorState === "loading" && (
            <span className="rounded-full bg-black/60 px-2.5 py-1 text-white">Đang tải bộ định vị khuôn mặt…</span>
          )}
          <span className="rounded-full bg-black/60 px-2.5 py-1 text-white">
            {phase === "sending" ? "Đang gửi 1 khung hình…" : phase === "done" ? "Đã phân tích khung hình" : "Chưa gửi khung hình nào"}
          </span>
        </div>

        {camState === "live" && verdict && phase === "aiming" && (
          <div className="absolute inset-x-0 bottom-0 space-y-2 bg-gradient-to-t from-black/80 to-transparent p-3 pt-8 text-white">
            <div className="flex flex-wrap gap-1.5 text-xs">
              {[
                ["Ánh sáng", verdict.light],
                ["Độ nét", verdict.focus],
                ["Độ ổn định", verdict.stability],
              ].map(([name, c]) => {
                const check = c as QualityVerdict["light"];
                return (
                  <span key={name as string} className={`rounded-full px-2.5 py-1 ${check.state === "ok" ? "bg-brand-600" : "bg-amber-500 text-black"}`}>
                    {check.state === "ok" ? "✓" : "!"} {name as string}: {check.label}
                  </span>
                );
              })}
              {detectorState === "ready" && !closeUp && (
                <span className={`rounded-full px-2.5 py-1 ${face?.present && !faceHint(face) ? "bg-brand-600" : "bg-amber-500 text-black"}`}>
                  {face?.present ? "✓" : "!"} Khuôn mặt: {face?.present ? (faceHint(face) ? "Chỉnh vị trí" : "Trong khung") : "Chưa thấy"}
                </span>
              )}
            </div>
            <p className="text-sm" aria-live="polite">
              {verdict.hint ?? (auto ? "Tốt — giữ yên, đang chọn khung hình rõ nhất…" : "Chất lượng tốt. Bấm “Phân tích khung này”.")}
            </p>
          </div>
        )}

        {phase === "sending" && (
          <div className="absolute inset-0 grid place-items-center bg-black/50 text-white">
            <Spinner label="Đang phân tích…" />
          </div>
        )}

        {(camState === "error" || camState === "paused" || camState === "idle") && (
          <div className="absolute inset-0 grid place-items-center p-6 text-center text-white">
            <div className="space-y-3">
              <p>{camState === "paused" ? "Camera đã tạm dừng khi bạn rời trang." : camError ?? "Camera chưa bật."}</p>
              <div className="flex flex-wrap justify-center gap-2">
                <Button onClick={() => startCamera(facing)}>Bật lại camera</Button>
                <Button variant="secondary" className="text-slate-900 dark:text-slate-100" onClick={goQuestions}>Trả lời câu hỏi</Button>
              </div>
            </div>
          </div>
        )}
      </div>

      {phase !== "done" && (
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          <Button
            className="col-span-2 text-lg sm:col-span-1 sm:text-base"
            disabled={camState !== "live" || phase !== "aiming"}
            onClick={() => {
              selector.current.take();
              // Vùng mặt: bộ định vị chạy trên máy không thấy mặt -> không hợp lệ, không gửi ảnh đi.
              if (isFace && !closeUp && detectorState === "ready" && !face?.present) {
                lastRejectAt.current = Date.now();
                setRejected({ subject: null });
                if (voiceOn && region) void speaker.say(mismatchSpeech(region.label, null));
                return;
              }
              void send(captureFull());
            }}
          >
            Phân tích khung này
          </Button>
          <Button
            variant="secondary"
            className="whitespace-nowrap px-2"
            disabled={camState === "starting"}
            onClick={() => {
              const next = facing === "user" ? "environment" : "user";
              setFacing(next);
              void startCamera(next);
            }}
          >
            🔄 Đổi camera
          </Button>
          <Button variant="secondary" className="whitespace-nowrap px-2" onClick={() => setAuto((a) => !a)} aria-pressed={auto}
            aria-label={auto ? "Tự chọn khung: Bật" : "Tự chọn khung: Tắt"}>
            {auto ? "🎯 Tự chọn: Bật" : "🎯 Tự chọn: Tắt"}
          </Button>
          <Button variant="secondary" className="col-span-2 sm:col-span-1" onClick={goQuestions}>⌨️ Nhập chữ</Button>
          {isFace && (
            <Button variant={closeUp ? "primary" : "secondary"} className="col-span-2 sm:col-span-4" aria-pressed={closeUp}
              onClick={() => setCloseUp((c) => !c)}>
              {closeUp ? "🔍 Cận cảnh (soi mụn): Bật — đưa camera sát 10–15 cm" : "🔍 Cận cảnh để soi mụn"}
            </Button>
          )}
          <div className="col-span-2 space-y-1 sm:col-span-4">
            <Button variant="secondary" className="w-full" onClick={toggleVoice} aria-pressed={voiceOn} disabled={voiceEngine === "none"}>
              {voiceOn && voiceEngine !== "none" ? "🔊 Trợ lý nói tiếng Việt: Bật" : "🔇 Trợ lý nói tiếng Việt: Tắt"}
            </Button>
            {voiceEngine === "none" && (
              <p className="text-xs text-slate-500">Chưa có giọng tiếng Việt: máy chủ chưa bật giọng đọc và trình duyệt không có giọng tiếng Việt.</p>
            )}
            {voiceEngine === "ai" && voiceOn && (
              <p className="text-xs text-slate-500">
                {speaker.isLocal()
                  ? "Giọng đọc tiếng Việt chạy trên máy chủ HealthLens — không gửi dữ liệu ra ngoài."
                  : "Đang dùng giọng đọc AI của Google (văn bản được gửi tới Google để chuyển thành giọng nói)."}
              </p>
            )}
          </div>
        </div>
      )}
      {region?.id === "face" && detectorState !== "off" && (
        <p className="text-xs text-slate-500">
          {detectorState === "unavailable"
            ? "Không tải được bộ định vị khuôn mặt — vẫn có thể quét bình thường."
            : "Bộ định vị khuôn mặt chạy trên thiết bị của bạn, chỉ kiểm tra vị trí khung hình, không nhận diện danh tính."}
        </p>
      )}

      {phase === "done" && frame && (
        <>
          <Card className="space-y-3">
            <div className="flex items-center justify-between gap-2">
              <h2 className="font-semibold">Ứng dụng nhìn thấy gì</h2>
              {voiceEngine && voiceEngine !== "none" && (
                <button className="text-sm text-brand-700 underline dark:text-brand-200" onClick={() => void speakFrame(frame.frame)}>
                  🔊 Nghe
                </button>
              )}
            </div>
            {frame.frame.quality === "unusable" ? (
              <Notice tone="warn">
                Ảnh chưa dùng được: {frame.frame.issues.join(" ") || "hãy thử lại."}
              </Notice>
            ) : frame.frame.no_abnormality_seen ? (
              <div className="rounded-xl border-2 border-emerald-400 bg-emerald-50 p-3 text-emerald-900 dark:bg-emerald-950 dark:text-emerald-100">
                <p className="text-lg font-bold">✓ Bình thường</p>
                <p className="text-sm">Không thấy dấu hiệu bất thường ở vùng đã quét.</p>
                {frame.frame.findings[0] && <p className="mt-1 text-xs opacity-80">{frame.frame.findings[0].description}</p>}
              </div>
            ) : frame.frame.findings.length > 0 || frame.frame.observed_issue ? (
              <>
                {frame.frame.observed_issue && (
                  <div className="rounded-xl border-2 border-amber-400 bg-amber-50 p-3 text-amber-950 dark:bg-amber-950 dark:text-amber-100">
                    <p className="text-xs font-medium uppercase tracking-wide opacity-80">Phát hiện</p>
                    <p className="text-lg font-bold">{frame.frame.observed_issue}</p>
                  </div>
                )}
                <ul className="list-disc space-y-1 pl-5 text-sm">
                  {frame.frame.findings.map((f, i) => (
                    <li key={i}>{f.description}{f.location ? ` — ${f.location}` : ""}</li>
                  ))}
                </ul>
                {frame.frame.acne && <AcneCard acne={frame.frame.acne} compact />}
                {frame.frame.possible_conditions.length > 0 && (
                  <div className="rounded-xl bg-slate-50 p-3 text-sm dark:bg-slate-800">
                    <p className="text-xs text-slate-500">Khả năng tham khảo — không phải chẩn đoán</p>
                    {frame.frame.possible_conditions.map((c) => (
                      <p key={c.name} className="mt-1"><strong>Có thể: {c.name}</strong> — {c.reason}</p>
                    ))}
                  </div>
                )}
                {frame.frame.visual_concern !== "none" && (
                  <Notice tone="warn">
                    {frame.frame.visual_concern === "urgent" ? "⚠ Nên đi khám sớm" : "🩺 Nên cho bác sĩ xem"}
                    {frame.frame.visual_concern_reason ? `: ${frame.frame.visual_concern_reason}` : "."}
                  </Notice>
                )}
              </>
            ) : aiProblem(frame.frame) ? (
              <Notice tone="warn">{aiProblem(frame.frame)}</Notice>
            ) : (
              <p className="text-sm text-slate-600 dark:text-slate-400">
                {frame.frame.provider === "mock"
                  ? "Máy chủ chưa bật AI nhận diện nên chưa có mô tả từ ảnh. Bạn vẫn nhận được đánh giá mức độ dựa trên dấu hiệu bên dưới."
                  : "Không mô tả được dấu hiệu từ khung hình này — thử quét lại gần hơn, đủ sáng."}
              </p>
            )}
            {frame.frame.quality === "poor" && frame.frame.issues.length > 0 && (
              <p className="text-xs text-amber-700 dark:text-amber-300">{frame.frame.issues.join(" ")}</p>
            )}
            {speech === "preparing" && voiceEngine === "ai" && (
              <p className="text-xs text-slate-500" role="status">🔊 Đang chuẩn bị giọng đọc…</p>
            )}
            {speech === "failed" && (
              <Notice tone="warn">
                {speaker.isLocal() ? "Chưa đọc được — trình duyệt có thể đang chặn tự phát âm thanh." : "Chưa đọc được bằng giọng AI — dịch vụ giọng nói miễn phí của Google đang bận hoặc hết lượt hôm nay."}{" "}
                <button className="font-medium underline" onClick={() => void speakFrame(frame.frame)}>Thử đọc lại</button>
                {!speaker.isLocal() && <span className="mt-1 block text-xs">Mẹo: mở bằng trình duyệt Edge để dùng giọng tiếng Việt có sẵn, không giới hạn lượt.</span>}
              </Notice>
            )}
            <Button variant="secondary" className="w-full" disabled={framesUsed >= MAX_FRAMES} onClick={() => { setFrame(null); setPhase("aiming"); }}>
              📷 Quét lại ({framesUsed}/{MAX_FRAMES})
            </Button>
          </Card>
          {frame.frame.quality !== "unusable" && region && (
            <QuickCheck scanId={scanId} region={region.id} beforeSubmit={stopTracks} />
          )}
        </>
      )}

      <Button variant="ghost" className="w-full text-red-600" onClick={stopScan}>■ Dừng quét và tắt camera</Button>
    </div>
  );
}
