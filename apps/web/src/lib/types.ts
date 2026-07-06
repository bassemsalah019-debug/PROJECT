/** Domain types mirroring the API DTOs (until `npm run gen:api` is run). */

export type Role = "interpreter" | "reviewer" | "admin";
export type InspectionStatus = "queued" | "running" | "done" | "failed";
export type ReviewStatus = "pending" | "approved" | "rejected";

export interface User {
  id: string;
  email: string;
  full_name: string | null;
  role: Role;
  is_active: boolean;
  created_at: string;
}

export interface Inspection {
  id: string;
  owner_id: string;
  source_filename: string;
  status: InspectionStatus;
  overlap: number;
  use_amp: boolean;
  small_strategy: string;
  error: string | null;
  fault_fraction: number | null;
  max_probability: number | null;
  runtime_seconds: number | null;
  result: Record<string, unknown> | null;
  review_status: ReviewStatus;
  review_comment: string | null;
  reviewer_id: string | null;
  reviewed_at: string | null;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
}

export interface InspectionListItem {
  id: string;
  source_filename: string;
  status: InspectionStatus;
  review_status: ReviewStatus;
  fault_fraction: number | null;
  runtime_seconds: number | null;
  created_at: string;
}

export interface Volume3D {
  data: Uint8Array; // probability * 255, C-order
  shape: [number, number, number];
  stride: number;
  maxProbability: number;
}

export interface AuditEntry {
  id: string;
  actor_id: string | null;
  action: string;
  target_type: string | null;
  target_id: string | null;
  detail: Record<string, unknown> | null;
  created_at: string;
}
