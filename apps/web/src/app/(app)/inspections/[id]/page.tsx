"use client";

import dynamic from "next/dynamic";
import { useParams, useRouter } from "next/navigation";
import { useMemo, useState } from "react";
import { AlertTriangle, Check, Loader2, Trash2, X } from "lucide-react";

import { ReviewBadge, StatusBadge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { SliceScrubber } from "@/components/viewer/slice-scrubber";
import {
  useDeleteInspection,
  useDims,
  useInspection,
  useInspectionStream,
  useReviewInspection,
  useVolume3D,
} from "@/lib/api/hooks";
import { useAuth } from "@/lib/auth-context";

const FaultVolume3D = dynamic(
  () => import("@/components/viewer/fault-volume-3d").then((m) => ({ default: m.FaultVolume3D })),
  {
    ssr: false,
    loading: () => <div className="grid h-full place-items-center text-sm text-faint">Loading 3D…</div>,
  },
);

const PRESETS = [
  { t: 0.25, label: "0.25 · real-data" },
  { t: 0.5, label: "0.50 · synthetic" },
];

export default function InspectionDetailPage() {
  const id = String(useParams().id);
  const router = useRouter();
  const { user } = useAuth();

  const { data: insp, isLoading } = useInspection(id);
  useInspectionStream(id, insp?.status);

  const done = insp?.status === "done";
  const { data: dims } = useDims(id, done);
  const { data: volume } = useVolume3D(id, done);

  const [threshold, setThreshold] = useState(0.5);
  const del = useDeleteInspection();

  // Live fault fraction recomputed from the decimated cube at the current threshold.
  const liveFraction = useMemo(() => {
    if (!volume) return null;
    const cut = Math.round(threshold * 255);
    let n = 0;
    for (let i = 0; i < volume.data.length; i++) if (volume.data[i]! >= cut) n++;
    return n / volume.data.length;
  }, [volume, threshold]);

  if (isLoading || !insp) {
    return (
      <div className="mx-auto max-w-6xl space-y-4">
        <Skeleton className="h-10 w-72" />
        <Skeleton className="h-[480px] w-full" />
      </div>
    );
  }

  const canReview = user && (user.role === "reviewer" || user.role === "admin");
  const canDelete = user && (user.id === insp.owner_id || user.role === "admin");
  const result = (insp.result ?? {}) as Record<string, any>;
  const inference = (result.inference ?? {}) as Record<string, any>;
  const shape = (result.shape ?? dims?.shape ?? []) as number[];

  async function onDelete() {
    if (!confirm("Delete this inspection?")) return;
    await del.mutateAsync(id);
    router.push("/inspections");
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      {/* header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0">
          <h2 className="truncate font-display text-2xl font-bold tracking-tight">
            {insp.source_filename}
          </h2>
          <div className="mt-1 flex items-center gap-2 text-xs text-faint">
            <span>{new Date(insp.created_at).toLocaleString()}</span>
            {shape.length === 3 && (
              <span className="font-mono">· {shape.join(" × ")}</span>
            )}
          </div>
        </div>
        <div className="flex items-center gap-2.5">
          <ReviewBadge status={insp.review_status} />
          <StatusBadge status={insp.status} />
          {canDelete && (
            <Button variant="ghost" size="sm" onClick={onDelete} loading={del.isPending}>
              <Trash2 className="h-4 w-4" />
            </Button>
          )}
        </div>
      </div>

      {/* processing / failed states */}
      {insp.status !== "done" && insp.status !== "failed" && (
        <Card>
          <CardBody className="flex flex-col items-center gap-3 py-20 text-center">
            <Loader2 className="h-8 w-8 animate-spin text-primary-400" />
            <p className="font-medium">Running fault detection…</p>
            <p className="text-sm text-muted">
              Tiling the volume, running the 3D U-Net, and stitching predictions. This streams
              live — no need to refresh.
            </p>
          </CardBody>
        </Card>
      )}

      {insp.status === "failed" && (
        <Card>
          <CardBody className="flex flex-col items-center gap-3 py-16 text-center">
            <AlertTriangle className="h-8 w-8 text-danger" />
            <p className="font-medium">Inference failed</p>
            <p className="max-w-lg text-sm text-muted">{insp.error ?? "Unknown error."}</p>
          </CardBody>
        </Card>
      )}

      {/* results */}
      {done && (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="space-y-6 lg:col-span-2">
            {/* 3D viewer */}
            <Card className="overflow-hidden">
              <CardHeader className="flex items-center justify-between">
                <CardTitle>3D fault model</CardTitle>
                <span className="text-xs text-faint">drag to rotate · scroll to zoom</span>
              </CardHeader>
              <div className="h-[440px] w-full bg-gradient-to-b from-base to-surface">
                {volume ? (
                  <FaultVolume3D volume={volume} threshold={threshold} />
                ) : (
                  <div className="grid h-full place-items-center text-sm text-faint">
                    Loading volume…
                  </div>
                )}
              </div>
              {/* shared threshold control */}
              <div className="space-y-2 border-t border-border px-5 py-4">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium uppercase tracking-wide text-muted">
                    Fault threshold
                  </span>
                  <div className="flex items-center gap-1.5">
                    {PRESETS.map((p) => (
                      <button
                        key={p.t}
                        onClick={() => setThreshold(p.t)}
                        className="rounded-md border border-border px-2 py-0.5 text-xs text-muted hover:bg-elevated"
                      >
                        {p.label}
                      </button>
                    ))}
                    <span className="ml-1 font-mono text-sm text-foreground">
                      {threshold.toFixed(2)}
                    </span>
                  </div>
                </div>
                <input
                  type="range"
                  min={0.05}
                  max={0.95}
                  step={0.05}
                  value={threshold}
                  onChange={(e) => setThreshold(Number(e.target.value))}
                  className="w-full accent-[var(--color-fault-500)]"
                />
              </div>
            </Card>

            {/* 2D scrubber */}
            <Card>
              <CardHeader>
                <CardTitle>2D slices</CardTitle>
              </CardHeader>
              <CardBody>
                {shape.length === 3 ? (
                  <SliceScrubber
                    inspectionId={id}
                    shape={shape as [number, number, number]}
                    threshold={threshold}
                  />
                ) : (
                  <Skeleton className="h-64 w-full" />
                )}
              </CardBody>
            </Card>
          </div>

          {/* metrics + review */}
          <div className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle>Metrics</CardTitle>
              </CardHeader>
              <CardBody className="space-y-3 text-sm">
                <Metric
                  label={`Fault voxels @ ${threshold.toFixed(2)}`}
                  value={liveFraction != null ? `${(liveFraction * 100).toFixed(2)}%` : "—"}
                />
                <Metric
                  label="Max probability"
                  value={insp.max_probability != null ? insp.max_probability.toFixed(3) : "—"}
                />
                <Metric
                  label="Runtime"
                  value={insp.runtime_seconds != null ? `${insp.runtime_seconds.toFixed(1)} s` : "—"}
                />
                <Metric label="Patches" value={inference.n_patches ?? "—"} />
                <Metric label="Tile overlap" value={insp.overlap} />
                <Metric label="Device" value={inference.device ?? "—"} />
              </CardBody>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Review</CardTitle>
              </CardHeader>
              <CardBody className="space-y-3">
                <div className="flex items-center gap-2 text-sm">
                  <span className="text-muted">Status</span>
                  <ReviewBadge status={insp.review_status} />
                </div>
                {insp.review_comment && (
                  <p className="rounded-lg bg-elevated px-3 py-2 text-sm text-muted">
                    “{insp.review_comment}”
                  </p>
                )}
                {canReview ? (
                  <ReviewForm id={id} />
                ) : (
                  <p className="text-xs text-faint">Only reviewers can approve or reject.</p>
                )}
              </CardBody>
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}

function Metric({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between border-b border-border pb-2 last:border-0 last:pb-0">
      <span className="text-muted">{label}</span>
      <span className="font-mono text-foreground">{value}</span>
    </div>
  );
}

function ReviewForm({ id }: { id: string }) {
  const review = useReviewInspection(id);
  const [comment, setComment] = useState("");

  return (
    <div className="space-y-2">
      <textarea
        value={comment}
        onChange={(e) => setComment(e.target.value)}
        placeholder="Optional comment…"
        rows={2}
        className="w-full rounded-lg border border-border bg-base px-3 py-2 text-sm placeholder:text-faint focus-visible:border-primary-500 focus-visible:outline-none"
      />
      <div className="flex gap-2">
        <Button
          size="sm"
          className="flex-1 bg-success/90 hover:bg-success"
          loading={review.isPending}
          onClick={() => review.mutate({ approve: true, comment: comment || undefined })}
        >
          <Check className="h-4 w-4" /> Approve
        </Button>
        <Button
          size="sm"
          variant="danger"
          className="flex-1"
          loading={review.isPending}
          onClick={() => review.mutate({ approve: false, comment: comment || undefined })}
        >
          <X className="h-4 w-4" /> Reject
        </Button>
      </div>
    </div>
  );
}
