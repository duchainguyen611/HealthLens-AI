// Copy MediaPipe WASM vào public/ để tự host (không phụ thuộc CDN), và tải model
// face detector nếu chưa có. Lỗi tải model không chặn build — runtime sẽ dùng URL gốc.
import { cpSync, existsSync, mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const out = join(root, "public", "mediapipe");
mkdirSync(out, { recursive: true });
cpSync(join(root, "node_modules", "@mediapipe", "tasks-vision", "wasm"), join(out, "wasm"), { recursive: true });

const model = join(out, "blaze_face_short_range.tflite");
const url =
  "https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/1/blaze_face_short_range.tflite";
if (!existsSync(model) && !process.env.SKIP_MODEL_DOWNLOAD) {
  try {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    writeFileSync(model, Buffer.from(await res.arrayBuffer()));
    console.log("[mediapipe] model downloaded");
  } catch (e) {
    console.warn(`[mediapipe] could not download model (${e.message}); runtime will fetch it from Google.`);
  }
}
console.log("[mediapipe] wasm ready in public/mediapipe");
