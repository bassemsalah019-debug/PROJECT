"use client";

import {
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import { useEffect } from "react";

import type {
  AuditEntry,
  Inspection,
  InspectionListItem,
  InspectionStatus,
  User,
  Volume3D,
} from "../types";
import { api } from "./client";
import { tokens } from "./tokens";

// --- inspections -------------------------------------------------------------
export function useInspections() {
  return useQuery({
    queryKey: ["inspections"],
    queryFn: () => api.get<InspectionListItem[]>("/inspections"),
  });
}

export function useInspection(id: string, opts?: { poll?: boolean }) {
  return useQuery({
    queryKey: ["inspection", id],
    queryFn: () => api.get<Inspection>(`/inspections/${id}`),
    refetchInterval: opts?.poll ? 2000 : false,
  });
}

export function useCreateInspection() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (form: FormData) => api.postForm<Inspection>("/inspections", form),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["inspections"] }),
  });
}

export function useReviewInspection(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { approve: boolean; comment?: string }) =>
      api.post<Inspection>(`/inspections/${id}/review`, body),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["inspection", id] });
      qc.invalidateQueries({ queryKey: ["inspections"] });
    },
  });
}

/** Live status via Server-Sent Events; updates the query cache until terminal. */
export function useInspectionStream(id: string, status: InspectionStatus | undefined) {
  const qc = useQueryClient();
  useEffect(() => {
    if (!id || status === "done" || status === "failed") return;
    const access = tokens.access;
    if (!access) return;

    const es = new EventSource(
      `/api/v1/inspections/${id}/events?token=${encodeURIComponent(access)}`,
    );
    es.onmessage = (e) => {
      try {
        const d = JSON.parse(e.data) as Partial<Inspection> & { status?: InspectionStatus };
        qc.setQueryData<Inspection>(["inspection", id], (prev) =>
          prev ? { ...prev, ...d } : prev,
        );
        if (d.status === "done" || d.status === "failed") {
          qc.invalidateQueries({ queryKey: ["inspection", id] });
          qc.invalidateQueries({ queryKey: ["inspections"] });
          es.close();
        }
      } catch {
        /* ignore malformed event */
      }
    };
    es.onerror = () => es.close();
    return () => es.close();
  }, [id, status, qc]);
}

export function useDeleteInspection() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => api.del(`/inspections/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["inspections"] }),
  });
}

export function useDims(id: string, enabled: boolean) {
  return useQuery({
    queryKey: ["dims", id],
    enabled,
    queryFn: () => api.get<{ shape: [number, number, number] }>(`/inspections/${id}/dims`),
  });
}

// --- 3D cube (binary) --------------------------------------------------------
export function useVolume3D(id: string, enabled: boolean) {
  return useQuery({
    queryKey: ["volume3d", id],
    enabled,
    staleTime: Infinity,
    queryFn: async (): Promise<Volume3D> => {
      const res = await api.raw(`/inspections/${id}/volume3d`);
      const buf = new Uint8Array(await res.arrayBuffer());
      const shape = (res.headers.get("X-Shape") ?? "0,0,0")
        .split(",")
        .map(Number) as [number, number, number];
      return {
        data: buf,
        shape,
        stride: Number(res.headers.get("X-Stride") ?? 1),
        maxProbability: Number(res.headers.get("X-Max-Prob") ?? 1),
      };
    },
  });
}

/** Build a slice request URL (fetched as a blob by the scrubber). */
export function slicePath(id: string, axis: number, index: number, kind: "seismic" | "prob") {
  return `/inspections/${id}/slice?axis=${axis}&index=${index}&kind=${kind}`;
}

// --- admin -------------------------------------------------------------------
export function useUsers(enabled: boolean) {
  return useQuery({
    queryKey: ["users"],
    enabled,
    queryFn: () => api.get<User[]>("/users"),
  });
}

export function useAudit(enabled: boolean) {
  return useQuery({
    queryKey: ["audit"],
    enabled,
    queryFn: () => api.get<AuditEntry[]>("/audit"),
  });
}
