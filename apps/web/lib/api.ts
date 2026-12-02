import type { FrameResponse, Question, Region, SafetyResult, ScanResult, ScanSummary } from "./types";

const BASE = "/api/v1";
// Theo từng tab (sessionStorage): đóng tab là mất — không có dữ liệu nào được giữ lâu dài.
const CLIENT_KEY = "healthlens.client_id";

function session(): Storage | null {
  try {
    return window.sessionStorage;
  } catch {
    return null;
  }
}

let memoryId: string | null = null;

/** UUID ngẫu nhiên cho tab hiện tại — chỉ để máy chủ biết phiên quét tạm là của tab này. */
export function getClientId(): string {
  const s = session();
  let id = s?.getItem(CLIENT_KEY) ?? memoryId;
  if (!id) {
    id = crypto.randomUUID();
    try {
      s?.setItem(CLIENT_KEY, id);
    } catch {
      /* ignore */
    }
  }
  memoryId = id;
  return id;
}

export class ApiError extends Error {
  constructor(public status: number, public code: string) {
    super(code);
  }
}

async function raw(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  headers.set("X-Client-Id", getClientId());
  if (init.body && !(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
  let res: Response;
  try {
    res = await fetch(BASE + path, { ...init, headers, cache: "no-store" });
  } catch {
    throw new ApiError(0, "network_error");
  }
  if (!res.ok) {
    let code = `http_${res.status}`;
    try {
      const body = await res.json();
      code = body?.detail?.code ?? code;
    } catch {
      /* ignore */
    }
    throw new ApiError(res.status, code);
  }
  return res;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await raw(path, init);
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

const json = (body: unknown) => JSON.stringify(body);

export interface Health {
  vision_provider: string;
  tts: { available: boolean; local: boolean; engine: string | null };
  storage: "memory";
  session_ttl_minutes: number;
}

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

/**
 * Chờ máy chủ sẵn sàng. API trên gói miễn phí (Render) ngủ khi không có truy cập và mất 30–60 giây để
 * khởi động lại; trong lúc đó proxy trả lỗi 5xx hoặc treo. Thử lại tới `maxWaitMs` thay vì báo lỗi ngay.
 */
async function waitForServer(maxWaitMs = 180_000): Promise<Health> {
  const deadline = Date.now() + maxWaitMs;
  for (;;) {
    try {
      return await request<Health>("/health", { signal: AbortSignal.timeout(25_000) });
    } catch (e) {
      const retryable = !(e instanceof ApiError) || e.status === 0 || e.status >= 500;
      if (!retryable || Date.now() + 3_000 > deadline) throw e;
      await sleep(3_000);
    }
  }
}

export const api = {
  health: () => request<Health>("/health"),
  waitForServer,
  regions: () => request<{ regions: Region[] }>("/regions").then((r) => r.regions),
  questionnaire: (region: string) =>
    request<{ questions: Question[]; rules_version: string }>(`/questionnaires/${region}`),
  createScan: (region: string) => request<ScanSummary>("/scans", { method: "POST", body: json({ region }) }),
  getScan: (id: string) => request<ScanSummary>(`/scans/${id}`),
  uploadFrame: (id: string, blob: Blob) => {
    const fd = new FormData();
    fd.append("file", blob, "frame.jpg");
    return request<FrameResponse>(`/scans/${id}/frames`, { method: "POST", body: fd });
  },
  submitSymptoms: (id: string, answers: Record<string, string>) =>
    request<{ scan: ScanSummary; safety: SafetyResult }>(`/scans/${id}/symptoms`, {
      method: "POST",
      body: json({ answers }),
    }),
  finalize: (id: string) => request<ScanResult>(`/scans/${id}/finalize`, { method: "POST" }),
  result: (id: string) => request<ScanResult>(`/scans/${id}/result`),
  stop: (id: string) => request<ScanSummary>(`/scans/${id}/stop`, { method: "POST" }),
  deleteScan: (id: string) => request<void>(`/scans/${id}`, { method: "DELETE" }),
  safetyCheck: (region: string, answers: Record<string, string>, text?: string) =>
    request<SafetyResult>("/safety/check", { method: "POST", body: json({ region, answers, text }) }),
  /** Giọng đọc tiếng Việt: trả object URL của file WAV. Gọi URL.revokeObjectURL khi xong. */
  ttsUrl: async (text: string) =>
    URL.createObjectURL(
      await (await raw("/tts", { method: "POST", body: json({ text }) })).blob(),
    ),
};

export function errorMessage(e: unknown): string {
  const code = e instanceof ApiError ? e.code : "unknown";
  const map: Record<string, string> = {
    network_error: "Không kết nối được máy chủ. Kiểm tra mạng hoặc thử lại.",
    scan_not_found: "Không tìm thấy phiên quét — kết quả chỉ được giữ tạm 30 phút và không được lưu lại. Hãy quét lại.",
    scan_closed: "Phiên quét đã kết thúc.",
    frame_limit_reached: "Đã đạt số khung hình tối đa cho phiên này.",
    rate_limited: "Bạn gửi quá nhanh, vui lòng đợi một chút.",
    frame_too_large: "Khung hình quá lớn.",
    invalid_image: "Không đọc được khung hình.",
    result_not_ready: "Kết quả chưa sẵn sàng.",
    region_not_available: "Vùng này chưa được hỗ trợ.",
    server_busy: "Máy chủ đang bận, vui lòng thử lại sau ít phút.",
  };
  return map[code] ?? "Đã có lỗi xảy ra. Vui lòng thử lại.";
}
