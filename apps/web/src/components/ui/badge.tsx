import { cn } from "@/lib/utils";
import type { InspectionStatus, ReviewStatus } from "@/lib/types";

const STATUS_STYLES: Record<InspectionStatus, string> = {
  queued: "bg-faint/15 text-muted",
  running: "bg-accent-500/15 text-accent-400",
  done: "bg-success/15 text-success",
  failed: "bg-danger/15 text-danger",
};

const REVIEW_STYLES: Record<ReviewStatus, string> = {
  pending: "bg-warning/15 text-warning",
  approved: "bg-success/15 text-success",
  rejected: "bg-danger/15 text-danger",
};

function Pill({ className, children }: { className?: string; children: React.ReactNode }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium capitalize",
        className,
      )}
    >
      {children}
    </span>
  );
}

export function StatusBadge({ status }: { status: InspectionStatus }) {
  return (
    <Pill className={STATUS_STYLES[status]}>
      {status === "running" && (
        <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-accent-400" />
      )}
      {status}
    </Pill>
  );
}

export function ReviewBadge({ status }: { status: ReviewStatus }) {
  return <Pill className={REVIEW_STYLES[status]}>{status}</Pill>;
}
