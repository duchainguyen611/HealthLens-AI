import { describe, expect, it } from "vitest";
import { splitForSpeech } from "../lib/voice";

describe("chia câu đọc thành đoạn ngắn", () => {
  const text =
    "Phát hiện: Mụn viêm nhẹ ở hai má. Kết quả: mức 2, Cần theo dõi. Theo dõi theo hướng dẫn; đi khám nếu kéo dài hoặc xấu đi. " +
    "Khi nào khám: Nếu không cải thiện sau khoảng 1–2 tuần hoặc xấu đi. Chuyên khoa: Da liễu. Đây là thông tin tham khảo, không thay thế bác sĩ.";

  it("giữ nguyên toàn bộ nội dung, theo đúng thứ tự", () => {
    const chunks = splitForSpeech(text);
    expect(chunks.join(" ").replace(/\s+/g, " ")).toBe(text.replace(/\s+/g, " "));
    expect(chunks.length).toBeGreaterThan(1);
  });

  it("đoạn đầu ngắn để bắt đầu đọc sớm, các đoạn sau không quá dài", () => {
    const chunks = splitForSpeech(text);
    expect(chunks[0].length).toBeLessThanOrEqual(70);
    for (const c of chunks) expect(c.length).toBeLessThanOrEqual(140);
  });

  it("câu ngắn giữ nguyên một đoạn", () => {
    expect(splitForSpeech("Bình thường.")).toEqual(["Bình thường."]);
    expect(splitForSpeech("")).toEqual([]);
  });

  it("câu rất dài không có dấu chấm vẫn được cắt theo dấu phẩy", () => {
    const long = Array.from({ length: 12 }, (_, i) => `ý số ${i} khá dài một chút`).join(", ");
    for (const c of splitForSpeech(long)) expect(c.length).toBeLessThanOrEqual(140);
  });
});
