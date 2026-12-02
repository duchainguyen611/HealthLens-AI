/**
 * Kiểm tra chất lượng khung hình cục bộ (không gửi đi đâu): độ sáng, độ nét, rung lắc.
 * Hàm thuần để có thể unit test. Ngưỡng là giá trị khởi điểm, cần hiệu chỉnh trên thiết bị thật.
 */

export interface FrameMetrics {
  brightness: number; // 0–255
  sharpness: number; // phương sai Laplacian trên ảnh thu nhỏ
  motion: number; // chênh lệch trung bình so với khung trước, 0–255
}

export interface QualityThresholds {
  dark: number;
  bright: number;
  blur: number;
  motion: number;
}

export const DEFAULT_THRESHOLDS: QualityThresholds = { dark: 60, bright: 205, blur: 40, motion: 10 };

export type CheckState = "ok" | "warn";

export interface QualityVerdict {
  ok: boolean;
  light: { state: CheckState; label: string };
  focus: { state: CheckState; label: string };
  stability: { state: CheckState; label: string };
  hint: string | null;
}

export function toGray(rgba: ArrayLike<number>, width: number, height: number): Float32Array {
  const out = new Float32Array(width * height);
  for (let i = 0, p = 0; i < out.length; i++, p += 4) {
    out[i] = 0.299 * rgba[p] + 0.587 * rgba[p + 1] + 0.114 * rgba[p + 2];
  }
  return out;
}

export function meanBrightness(gray: Float32Array): number {
  let s = 0;
  for (let i = 0; i < gray.length; i++) s += gray[i];
  return gray.length ? s / gray.length : 0;
}

export function laplacianVariance(gray: Float32Array, width: number, height: number): number {
  let sum = 0;
  let sumSq = 0;
  let n = 0;
  for (let y = 1; y < height - 1; y++) {
    for (let x = 1; x < width - 1; x++) {
      const i = y * width + x;
      const v = gray[i - width] + gray[i + width] + gray[i - 1] + gray[i + 1] - 4 * gray[i];
      sum += v;
      sumSq += v * v;
      n++;
    }
  }
  if (!n) return 0;
  const mean = sum / n;
  return sumSq / n - mean * mean;
}

export function meanAbsDiff(a: Float32Array, b: Float32Array | null): number {
  if (!b || a.length !== b.length) return 0;
  let s = 0;
  for (let i = 0; i < a.length; i++) s += Math.abs(a[i] - b[i]);
  return s / a.length;
}

export function judge(m: FrameMetrics, t: QualityThresholds = DEFAULT_THRESHOLDS): QualityVerdict {
  const light =
    m.brightness < t.dark
      ? { state: "warn" as const, label: "Quá tối" }
      : m.brightness > t.bright
        ? { state: "warn" as const, label: "Quá chói" }
        : { state: "ok" as const, label: "Tốt" };
  const focus = m.sharpness < t.blur ? { state: "warn" as const, label: "Mờ" } : { state: "ok" as const, label: "Rõ" };
  const stability =
    m.motion > t.motion ? { state: "warn" as const, label: "Rung" } : { state: "ok" as const, label: "Ổn định" };

  let hint: string | null = null;
  if (light.label === "Quá tối") hint = "Tăng ánh sáng hoặc di chuyển tới gần cửa sổ.";
  else if (light.label === "Quá chói") hint = "Tránh đèn chiếu thẳng, nghiêng nhẹ camera.";
  else if (stability.state === "warn") hint = "Giữ điện thoại yên trong giây lát.";
  else if (focus.state === "warn") hint = "Lùi ra một chút hoặc chạm để lấy nét.";

  return { ok: light.state === "ok" && focus.state === "ok" && stability.state === "ok", light, focus, stability, hint };
}

/**
 * Smart Frame Selection: chọn khung nét nhất trong chuỗi khung đạt chất lượng liên tục.
 * Trả về true khi chuỗi đủ dài để gửi phân tích.
 */
export class FrameSelector<T> {
  private streakStart: number | null = null;
  private best: { score: number; value: T } | null = null;

  constructor(private readonly holdMs = 1200) {}

  push(now: number, ok: boolean, score: number, capture: () => T): boolean {
    if (!ok) {
      this.streakStart = null;
      this.best = null;
      return false;
    }
    if (this.streakStart === null) this.streakStart = now;
    if (!this.best || score > this.best.score) this.best = { score, value: capture() };
    return now - this.streakStart >= this.holdMs;
  }

  take(): T | null {
    const v = this.best?.value ?? null;
    this.streakStart = null;
    this.best = null;
    return v;
  }
}
