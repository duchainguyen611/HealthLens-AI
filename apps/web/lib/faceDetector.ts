"use client";

/**
 * Định vị khuôn mặt cục bộ bằng MediaPipe FaceDetector — chỉ để kiểm tra "có khuôn mặt trong
 * khung và đủ lớn". Không nhận diện danh tính, không chẩn đoán, không gửi khung hình đi đâu.
 * WASM được phục vụ từ /mediapipe/wasm (copy lúc build); model ưu tiên bản tự host.
 */

import type { FaceDetector } from "@mediapipe/tasks-vision";

const WASM_BASE = "/mediapipe/wasm";
const MODEL_LOCAL = "/mediapipe/blaze_face_short_range.tflite";
const MODEL_REMOTE =
  "https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/1/blaze_face_short_range.tflite";

export interface FaceCheck {
  present: boolean;
  /** Tỷ lệ diện tích khuôn mặt / khung hình (0–1). */
  coverage: number;
  centered: boolean;
}

let loading: Promise<FaceDetector | null> | null = null;
let consoleFiltered = false;

/**
 * WASM của MediaPipe ghi log thông tin (ví dụ "INFO: Created TensorFlow Lite XNNPACK delegate for CPU.")
 * vào stderr -> console.error, khiến Next.js báo "Issue" dù không có lỗi. Chỉ hạ đúng các dòng "INFO:" xuống
 * console.info; mọi lỗi thật vẫn đi qua console.error như cũ.
 */
function filterMediapipeInfoLogs() {
  if (consoleFiltered || typeof console === "undefined") return;
  consoleFiltered = true;
  const original = console.error.bind(console);
  console.error = (...args: unknown[]) => {
    if (typeof args[0] === "string" && args[0].startsWith("INFO: ")) {
      console.info(...args);
      return;
    }
    original(...args);
  };
}

async function modelUrl(): Promise<string> {
  try {
    const r = await fetch(MODEL_LOCAL, { method: "HEAD" });
    if (r.ok) return MODEL_LOCAL;
  } catch {
    /* ignore */
  }
  return MODEL_REMOTE;
}

export function loadFaceDetector(): Promise<FaceDetector | null> {
  if (!loading) {
    filterMediapipeInfoLogs();
    loading = (async () => {
      try {
        const { FaceDetector, FilesetResolver } = await import("@mediapipe/tasks-vision");
        const fileset = await FilesetResolver.forVisionTasks(WASM_BASE);
        return await FaceDetector.createFromOptions(fileset, {
          baseOptions: { modelAssetPath: await modelUrl(), delegate: "CPU" },
          runningMode: "VIDEO",
          minDetectionConfidence: 0.6,
        });
      } catch (e) {
        console.warn("FaceDetector unavailable", e);
        loading = null;
        return null;
      }
    })();
  }
  return loading;
}

export function checkFace(detector: FaceDetector, video: HTMLVideoElement, ts: number): FaceCheck {
  const res = detector.detectForVideo(video, ts);
  const box = res.detections[0]?.boundingBox;
  if (!box || !video.videoWidth) return { present: false, coverage: 0, centered: false };
  const coverage = (box.width * box.height) / (video.videoWidth * video.videoHeight);
  const cx = (box.originX + box.width / 2) / video.videoWidth;
  const cy = (box.originY + box.height / 2) / video.videoHeight;
  return { present: true, coverage, centered: Math.abs(cx - 0.5) < 0.2 && Math.abs(cy - 0.5) < 0.22 };
}

export function faceHint(f: FaceCheck | null): string | null {
  if (!f) return null;
  if (!f.present) return "Chưa thấy khuôn mặt — đưa mặt vào giữa khung.";
  if (!f.centered) return "Đưa khuôn mặt vào giữa khung.";
  if (f.coverage < 0.08) return "Đưa camera lại gần hơn một chút.";
  if (f.coverage > 0.6) return "Lùi ra xa một chút để thấy toàn bộ khuôn mặt.";
  return null;
}
