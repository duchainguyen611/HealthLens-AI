/** Soạn câu đọc tiếng Việt từ dữ liệu đã kiểm duyệt (hàm thuần, có unit test). */

import type { FrameResponse, ScanResult } from "./types";

const MAX = 600;

function join(parts: (string | null | undefined | false)[]): string {
  const text = parts
    .filter(Boolean)
    .map((p) => (p as string).trim().replace(/[.。]+$/, ""))
    .filter(Boolean)
    .join(". ");
  return clip(text ? `${text}.` : "");
}

/** Cắt theo câu để không vượt giới hạn TTS. */
export function clip(text: string, max = MAX): string {
  if (text.length <= max) return text;
  const cut = text.slice(0, max);
  const end = Math.max(cut.lastIndexOf(". "), cut.lastIndexOf("; "));
  return (end > 80 ? cut.slice(0, end + 1) : cut).trim();
}

export function frameSpeech(f: FrameResponse["frame"]): string {
  if (f.quality === "unusable") return join(["Ảnh chưa dùng được", f.issues[0], "Hãy quét lại"]);
  if (f.no_abnormality_seen) {
    return join([
      "Bình thường. Ứng dụng không thấy dấu hiệu bất thường ở vùng đã quét",
      "Bạn có dấu hiệu nguy hiểm nào trong danh sách bên dưới không",
    ]);
  }
  const findings = f.findings.slice(0, 3).map((x) => x.description);
  const conditions = f.possible_conditions.slice(0, 2).map((c) => c.name);
  return join([
    f.observed_issue && `Phát hiện: ${f.observed_issue}`,
    findings.length
      ? `Ứng dụng nhìn thấy: ${findings.join("; ")}`
      : !f.observed_issue &&
        (f.limitations.find((l) => /hết lượt/.test(l))
          ? "AI nhận diện hình ảnh đã hết lượt miễn phí hôm nay nên chưa phân tích được ảnh"
          : "Chưa mô tả được dấu hiệu từ ảnh"),
    f.acne && acneSpeech(f.acne),
    conditions.length > 0 && `Có thể là ${conditions.join(" hoặc ")}, chỉ để tham khảo, không phải chẩn đoán`,
    f.visual_concern === "urgent" && `Nên đi khám sớm${f.visual_concern_reason ? `: ${f.visual_concern_reason}` : ""}`,
    f.visual_concern === "see_doctor" && `Nên cho bác sĩ xem${f.visual_concern_reason ? `: ${f.visual_concern_reason}` : ""}`,
    "Bạn có dấu hiệu nguy hiểm nào trong danh sách bên dưới không",
  ]);
}

export function resultSpeech(r: ScanResult): string {
  if (r.triage.normal) return join([`Kết quả: ${r.triage.label}`, r.triage.action, "Đây là thông tin tham khảo, không thay thế bác sĩ"]);
  const levelWord = r.triage.level === "UNKNOWN" ? "" : `mức ${r.triage.level}, `;
  const care = [...r.care_plan.first_aid, ...r.care_plan.skin_care, ...(r.care_plan.self_care ?? [])].slice(0, 2).map((c) => c.text);
  return join([
    r.triage.level !== "5" && r.observed_issue && `Phát hiện: ${r.observed_issue}`,
    `Kết quả: ${levelWord}${r.triage.label}`,
    r.triage.action,
    r.triage.level !== "1" && r.triage.reason,
    r.follow_up && r.triage.level !== "5" && `Khi nào khám: ${r.follow_up.timeframe}. Chuyên khoa: ${r.follow_up.specialty}`,
    r.triage.level !== "5" && r.findings.length > 0 && `Dấu hiệu nhìn thấy: ${r.findings.slice(0, 2).map((f) => f.description).join("; ")}`,
    r.triage.level !== "5" && r.acne && acneSpeech(r.acne),
    ...(r.triage.level === "5" ? care : care.slice(0, 1)),
    "Đây là thông tin tham khảo, không thay thế bác sĩ",
  ]);
}

export function acneSpeech(a: { types: string[]; locations: string[]; severity: string | null }): string {
  // "Nhân mụn (đầu đen/đầu trắng)" -> "nhân mụn": bỏ phần chú thích trong ngoặc khi đọc.
  const types = a.types.map((t) => t.replace(/\s*\(.*\)$/, "").toLowerCase()).join(", ");
  const where = a.locations.length ? ` ở ${a.locations.join(", ")}` : "";
  const severity = a.severity ? `. Mức độ ước lượng: ${a.severity.toLowerCase()}, chỉ để tham khảo` : "";
  return `Mụn: ${types}${where}${severity}`;
}

export function mismatchSpeech(regionLabel: string, subject: string | null): string {
  return join([
    `Ảnh không hợp lệ. Đây không phải ${regionLabel.toLowerCase()}${subject ? `, ảnh có vẻ là ${subject}` : ""}`,
    `Hãy đưa ${regionLabel.toLowerCase()} vào khung để quét lại`,
  ]);
}

export function emergencySpeech(messages: string[]): string {
  return join(["Dấu hiệu cần cấp cứu. Hãy gọi 115 ngay", messages[0]]);
}
