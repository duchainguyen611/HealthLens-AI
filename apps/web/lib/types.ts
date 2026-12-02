export type TriageLevel = "1" | "2" | "3" | "4" | "5" | "UNKNOWN";
export type Severity = "emergency" | "urgent" | "see_doctor";

export interface Region {
  id: string;
  label: string;
  enabled: boolean;
  specialty: string;
  guidance: string;
  camera: "user" | "environment";
  experimental: boolean;
  disabled_reason: string | null;
}

export interface QuestionFlag {
  when: string;
  severity: Severity;
  message: string;
}

export interface Question {
  id: string;
  text: string;
  type: "yes_no" | "choice" | "text";
  short: string;
  essential: boolean;
  red_flag: boolean;
  quick_label: string;
  options: { value: string; label: string }[];
  flags: QuestionFlag[];
}

export interface ScanSummary {
  id: string;
  region: string;
  status: string;
  image_quality: string | null;
  frames_analyzed: number;
  created_at: string;
}

export interface Finding {
  description: string;
  location?: string | null;
}

export interface FrameResponse {
  scan: ScanSummary;
  frame: {
    quality: "adequate" | "poor" | "unusable";
    brightness: number;
    sharpness: number;
    issues: string[];
    provider: string;
    camera_guidance: string | null;
    findings: Finding[];
    possible_conditions: { name: string; status: "possible"; reason: string }[];
    visual_concern: "none" | "see_doctor" | "urgent";
    visual_concern_reason: string | null;
    no_abnormality_seen: boolean;
    /** Câu ngắn "đang có dấu hiệu gì" khi ảnh không bình thường. */
    observed_issue?: string | null;
    /** false = ảnh không phải vùng đã chọn (quét nhầm chỗ) — khung hình bị bỏ, cần quét lại. */
    region_match: boolean;
    detected_subject: string | null;
    acne: { types: string[]; locations: string[]; severity: string | null; note: string } | null;
    limitations: string[];
  };
}

export interface SafetyResult {
  level: TriageLevel;
  reason: string;
  emergency: boolean;
  self_harm: boolean;
  flags: { code: string; severity: Severity; message: string }[];
  missing: string[];
  rules_version: string;
}

export interface CareItem {
  text: string;
  source_ids: string[];
}

export interface ScanResult {
  schema_version: string;
  scan_id: string;
  body_region: string;
  region_label: string;
  image_quality: string | null;
  findings: Finding[];
  possible_conditions: { name: string; status: "possible"; reason: string }[];
  acne?: { types: string[]; locations: string[]; severity: string | null; note: string } | null;
  observed_issue?: string | null;
  triage: { level: TriageLevel; label: string; action: string; reason: string; rules_version: string; normal?: boolean };
  active_flags: { code: string; severity: Severity; message: string }[];
  missing_information: string[];
  care_plan: Record<"first_aid" | "skin_care" | "self_care" | "nutrition" | "sleep" | "lifestyle", CareItem[]>;
  medication_information: { text: string; caution: string; source_ids: string[] }[];
  watch_for: string[];
  follow_up: { timeframe: string; specialty: string; note: string | null } | null;
  sources: { id: string; title: string; publisher: string; url: string; review_status: string; last_checked: string | null }[];
  limitations: string[];
  content_reviewed: boolean;
  generated_at: string;
  versions: Record<string, string>;
}
