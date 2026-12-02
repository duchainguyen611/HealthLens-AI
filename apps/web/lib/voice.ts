"use client";

/**
 * Giọng nói tiếng Việt — thứ tự ưu tiên:
 * 1. Giọng tiếng Việt "Natural/Online" của trình duyệt (ví dụ Edge HoaiMy): tự nhiên, tức thì.
 * 2. Giọng đọc trên máy chủ HealthLens (Piper, offline): luôn có, không giới hạn lượt, không gửi dữ liệu ra ngoài.
 * 3. Giọng tiếng Việt thường của trình duyệt.
 * 4. Giọng Gemini qua máy chủ (hạn mức thấp) — dự phòng cuối.
 * - Chỉ đọc NGUYÊN VĂN văn bản ứng dụng đã tạo/kiểm duyệt, không để AI tự nói lời tư vấn.
 */

import { api } from "./api";

export type VoiceEngine = "browser" | "ai" | "none";
const PREF_KEY = "healthlens.voice_guidance";

export function ttsSupported(): boolean {
  return typeof window !== "undefined" && "speechSynthesis" in window;
}

/** Mặc định BẬT: AI tự đọc kết quả. Người dùng tắt thì ghi nhớ. */
export function voiceEnabled(): boolean {
  try {
    const v = localStorage.getItem(PREF_KEY);
    return v === null ? true : v === "1";
  } catch {
    return true;
  }
}

const SPEAK_RESULT_KEY = "healthlens.speak_result";

/** Đánh dấu: vừa quét xong phiên này -> trang kết quả tự đọc khi mở. */
export function markSpeakResult(scanId: string): void {
  try {
    sessionStorage.setItem(SPEAK_RESULT_KEY, scanId);
  } catch {
    /* ignore */
  }
}

/** Trả true một lần duy nhất cho phiên vừa quét (mở lại từ lịch sử thì không tự đọc). */
export function consumeSpeakResult(scanId: string): boolean {
  try {
    if (sessionStorage.getItem(SPEAK_RESULT_KEY) !== scanId) return false;
    sessionStorage.removeItem(SPEAK_RESULT_KEY);
    return true;
  } catch {
    return false;
  }
}

export function setVoiceEnabled(on: boolean): void {
  try {
    localStorage.setItem(PREF_KEY, on ? "1" : "0");
  } catch {
    /* ignore */
  }
}

function waitForVoices(timeoutMs = 1200): Promise<SpeechSynthesisVoice[]> {
  if (!ttsSupported()) return Promise.resolve([]);
  const now = window.speechSynthesis.getVoices();
  if (now.length) return Promise.resolve(now);
  return new Promise((resolve) => {
    const done = () => resolve(window.speechSynthesis.getVoices());
    window.speechSynthesis.addEventListener("voiceschanged", done, { once: true });
    window.setTimeout(done, timeoutMs);
  });
}

async function vietnameseBrowserVoices(): Promise<{ natural: SpeechSynthesisVoice | null; any: SpeechSynthesisVoice | null }> {
  const voices = (await waitForVoices()).filter((v) => v.lang.toLowerCase().replace("_", "-").startsWith("vi"));
  return { natural: voices.find((v) => /natural|online/i.test(v.name)) ?? null, any: voices[0] ?? null };
}

/** Đọc số điện thoại khẩn cấp theo cách nói tiếng Việt. */
export function speakable(text: string): string {
  return text
    .replace(/\b115\b/g, "một một năm")
    .replace(/\s*—\s*/g, ", ")
    .replace(/[⚠🩺🚨📞✓•]/gu, "")
    .replace(/\s+/g, " ")
    .trim();
}

/** WAV im lặng rất ngắn — phát trong lần chạm đầu tiên để trình duyệt điện thoại cho phép tự phát âm thanh sau đó. */
const SILENT_WAV =
  "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAIA+AAACABAAZGF0YQAAAAA=";

/** Nếu máy chủ tạo giọng chậm hơn mức này (ví dụ máy chủ miễn phí yếu) -> chuyển sang giọng có sẵn của trình duyệt. */
const SLOW_SERVER_MS = 6000;

/** Chia câu đọc thành các đoạn ngắn để máy chủ tạo nhanh và phát nối tiếp. */
export function splitForSpeech(text: string, max = 140): string[] {
  const sentences = text.match(/[^.!?;]+[.!?;]*/g)?.map((x) => x.trim()).filter(Boolean) ?? [];
  const out: string[] = [];
  let cur = "";
  for (const sentence of sentences) {
    // Câu quá dài: cắt tiếp theo dấu phẩy.
    const parts = sentence.length > max ? sentence.split(/(?<=,)\s+/) : [sentence];
    for (const part of parts) {
      // Đoạn đầu tiên giữ thật ngắn để bắt đầu đọc sớm nhất.
      const limit = out.length === 0 ? Math.min(max, 70) : max;
      if (cur && (cur + " " + part).length > limit) {
        out.push(cur);
        cur = part;
      } else {
        cur = cur ? `${cur} ${part}` : part;
      }
    }
  }
  if (cur) out.push(cur);
  return out;
}

class Speaker {
  private engine: Promise<VoiceEngine> | null = null;
  private browserVoice: SpeechSynthesisVoice | null = null;
  /** Giọng tiếng Việt bất kỳ của trình duyệt — dự phòng khi máy chủ quá chậm. */
  private fallbackVoice: SpeechSynthesisVoice | null = null;
  private serverSlow = false;
  private player: HTMLAudioElement | null = null;
  private unlockInstalled = false;
  private aiAvailable = false;
  private unlimited = false;
  private audio: HTMLAudioElement | null = null;
  private audioUrl: string | null = null;
  private last = "";
  private lastAt = 0;
  private seq = 0;

  /**
   * Chọn engine. serverAvailable: máy chủ đọc được cho người dùng này;
   * unlimited: giọng máy chủ chạy cục bộ (Piper) — không giới hạn lượt, không gửi dữ liệu ra ngoài.
   */
  configure(serverAvailable: boolean, unlimited = false): Promise<VoiceEngine> {
    if (this.aiAvailable !== serverAvailable || this.unlimited !== unlimited) this.engine = null;
    this.aiAvailable = serverAvailable;
    this.unlimited = unlimited;
    this.engine ??= (async () => {
      const { natural, any } = await vietnameseBrowserVoices();
      this.browserVoice = null;
      this.fallbackVoice = any;
      if (any && this.serverSlow) {
        this.browserVoice = natural ?? any;
        return "browser";
      }
      if (natural) {
        this.browserVoice = natural;
        return "browser";
      }
      if (serverAvailable && unlimited) return "ai";
      if (any) {
        this.browserVoice = any;
        return "browser";
      }
      return serverAvailable ? "ai" : "none";
    })();
    return this.engine;
  }

  /** Giọng máy chủ cục bộ (không giới hạn, không gửi ra ngoài)? */
  isLocal(): boolean {
    return this.unlimited;
  }

  /**
   * Hướng dẫn camera ngắn, lặp lại. Dùng giọng trình duyệt hoặc giọng máy chủ cục bộ;
   * KHÔNG dùng Gemini vì hạn mức thấp — để dành cho kết quả và cảnh báo.
   */
  hint(text: string | null, minGapMs = 4000): void {
    if (!text || !(this.browserVoice || this.unlimited)) return;
    const now = Date.now();
    if (text === this.last || now - this.lastAt < minGapMs) return;
    void this.say(text);
  }

  /** Đọc câu quan trọng. Trả "ok" nếu đã bắt đầu đọc, "superseded" nếu bị câu mới thay, "failed" nếu không đọc được. */
  async say(text: string): Promise<"ok" | "superseded" | "failed"> {
    const spoken = speakable(text);
    if (!spoken) return "failed";
    this.last = text;
    this.lastAt = Date.now();
    const engine = await (this.engine ?? this.configure(this.aiAvailable));
    const mySeq = ++this.seq;
    this.stop(false);
    if (engine === "browser" && this.browserVoice) {
      const u = new SpeechSynthesisUtterance(spoken);
      u.lang = this.browserVoice.lang;
      u.voice = this.browserVoice;
      window.speechSynthesis.speak(u);
      return "ok";
    }
    if (engine !== "ai") return "failed";
    return this.playServer(spoken.slice(0, 600), mySeq);
  }

  private speakBrowser(text: string, voice: SpeechSynthesisVoice): void {
    const u = new SpeechSynthesisUtterance(text);
    u.lang = voice.lang;
    u.voice = voice;
    window.speechSynthesis.speak(u);
  }

  /** Một thẻ audio dùng chung, được "mở khóa" ở lần chạm đầu tiên (iOS/Android chặn tự phát nếu không). */
  private audioEl(): HTMLAudioElement {
    this.player ??= new Audio();
    return this.player;
  }

  /** Gọi sớm (khi trang tải): lần chạm/bấm phím đầu tiên sẽ mở khóa phát âm thanh cho cả phiên. */
  installUnlock(): void {
    if (this.unlockInstalled || typeof window === "undefined") return;
    this.unlockInstalled = true;
    const unlock = () => {
      const a = this.audioEl();
      if (!a.src || a.src === SILENT_WAV) {
        a.src = SILENT_WAV;
        void a.play().catch(() => {});
      }
      if (ttsSupported()) window.speechSynthesis.resume();
      window.removeEventListener("pointerdown", unlock, true);
      window.removeEventListener("keydown", unlock, true);
    };
    window.addEventListener("pointerdown", unlock, true);
    window.addEventListener("keydown", unlock, true);
  }

  /** Đọc bằng giọng máy chủ: từng đoạn ngắn, tải trước đoạn kế tiếp trong lúc đang phát. */
  private async playServer(text: string, mySeq: number): Promise<"ok" | "superseded" | "failed"> {
    const chunks = splitForSpeech(text);
    if (!chunks.length) return "failed";
    const fetchChunk = (t: string) => api.ttsUrl(t);
    try {
      // Đoạn đầu: nếu máy chủ quá chậm và máy có giọng tiếng Việt -> đọc bằng trình duyệt ngay.
      const first = fetchChunk(chunks[0]);
      const slow = new Promise<"slow">((r) => window.setTimeout(() => r("slow"), SLOW_SERVER_MS));
      const winner = this.fallbackVoice ? await Promise.race([first, slow]) : await first;
      if (mySeq !== this.seq) return "superseded";
      if (winner === "slow" && this.fallbackVoice) {
        void first.then((u) => URL.revokeObjectURL(u)).catch(() => {});
        this.serverSlow = true;
        this.browserVoice = this.fallbackVoice;
        this.engine = Promise.resolve("browser");
        this.speakBrowser(text, this.fallbackVoice);
        return "ok";
      }
      let next: Promise<string> | null = chunks.length > 1 ? fetchChunk(chunks[1]) : null;
      let url = winner as string;
      for (let i = 0; ; i++) {
        if (mySeq !== this.seq) {
          URL.revokeObjectURL(url);
          return "superseded";
        }
        this.audioUrl = url;
        const a = this.audioEl();
        a.src = url;
        this.audio = a;
        const ended = new Promise<void>((resolve) => {
          a.onended = () => resolve();
          a.onerror = () => resolve();
        });
        await a.play();
        if (!next) return "ok";
        const following = i + 2 < chunks.length ? chunks[i + 2] : null;
        const nextUrl = await next;
        next = following ? fetchChunk(following) : null;
        await ended;
        URL.revokeObjectURL(url);
        this.audioUrl = null;
        url = nextUrl;
      }
    } catch {
      // Máy chủ bận / trình duyệt chặn tự phát âm thanh: báo để giao diện hiện nút thử lại.
      return mySeq === this.seq ? "failed" : "superseded";
    }
  }

  stop(bumpSeq = true): void {
    if (bumpSeq) this.seq++;
    if (ttsSupported()) window.speechSynthesis.cancel();
    this.audio?.pause();
    if (this.audio) {
      this.audio.onended = null;
      this.audio.onerror = null;
    }
    this.audio = null;
    if (this.audioUrl) URL.revokeObjectURL(this.audioUrl);
    this.audioUrl = null;
  }
}

let speaker: Speaker | null = null;
export function getSpeaker(): Speaker {
  speaker ??= new Speaker();
  speaker.installUnlock();
  return speaker;
}

/** Cấu hình speaker theo máy chủ + đồng ý hiện tại. */
export async function setupSpeaker(): Promise<VoiceEngine> {
  let server = false;
  let local = false;
  try {
    const health = await api.health();
    local = health.tts.local;
    server = health.tts.available;
  } catch {
    /* ignore */
  }
  return getSpeaker().configure(server, local);
}

// ---------- Đọc chính tả (giữ nguyên) ----------

interface RecognitionLike {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  onresult: ((e: { resultIndex: number; results: ArrayLike<{ isFinal: boolean; 0: { transcript: string } }> }) => void) | null;
  onerror: ((e: { error: string }) => void) | null;
  onend: (() => void) | null;
  start(): void;
  stop(): void;
}

type RecognitionCtor = new () => RecognitionLike;

function recognitionCtor(): RecognitionCtor | null {
  if (typeof window === "undefined") return null;
  const w = window as unknown as { SpeechRecognition?: RecognitionCtor; webkitSpeechRecognition?: RecognitionCtor };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

export function dictationSupported(): boolean {
  return recognitionCtor() !== null;
}

/** Bắt đầu đọc chính tả tiếng Việt. Trả về hàm dừng. */
export function startDictation(handlers: {
  onText: (finalText: string) => void;
  onError: (code: string) => void;
  onEnd: () => void;
}): () => void {
  const Ctor = recognitionCtor();
  if (!Ctor) {
    handlers.onError("unsupported");
    return () => {};
  }
  const rec = new Ctor();
  rec.lang = "vi-VN";
  rec.interimResults = false;
  rec.continuous = false;
  rec.onresult = (e) => {
    let text = "";
    for (let i = e.resultIndex; i < e.results.length; i++) if (e.results[i].isFinal) text += e.results[i][0].transcript;
    if (text) handlers.onText(text.trim());
  };
  rec.onerror = (e) => handlers.onError(e.error);
  rec.onend = handlers.onEnd;
  rec.start();
  return () => rec.stop();
}
