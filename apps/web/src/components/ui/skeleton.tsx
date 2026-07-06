import { cn } from "@/lib/utils";

export function Skeleton({ className }: { className?: string }) {
  return (
    <div
      className={cn(
        "animate-pulse rounded-md bg-elevated/80",
        "bg-gradient-to-r from-elevated via-border to-elevated bg-[length:200%_100%]",
        className,
      )}
    />
  );
}
