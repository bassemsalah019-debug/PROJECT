"use client";

import Link from "next/link";
import { ArrowRight, CheckCircle2, Layers, Loader2, UploadCloud } from "lucide-react";

import { ReviewBadge, StatusBadge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useInspections } from "@/lib/api/hooks";

export default function DashboardPage() {
  const { data, isLoading } = useInspections();
  const items = data ?? [];

  const stats = {
    total: items.length,
    done: items.filter((i) => i.status === "done").length,
    active: items.filter((i) => i.status === "queued" || i.status === "running").length,
    approved: items.filter((i) => i.review_status === "approved").length,
  };

  const tiles = [
    { label: "Total inspections", value: stats.total, icon: Layers },
    { label: "Completed", value: stats.done, icon: CheckCircle2 },
    { label: "In progress", value: stats.active, icon: Loader2 },
    { label: "Approved", value: stats.approved, icon: CheckCircle2 },
  ];

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="font-display text-2xl font-bold tracking-tight">Overview</h2>
          <p className="text-sm text-muted">Your seismic fault-detection activity.</p>
        </div>
        <Link href="/inspections/new">
          <Button>
            <UploadCloud className="h-4 w-4" /> New detection
          </Button>
        </Link>
      </div>

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {tiles.map((t) => (
          <Card key={t.label}>
            <CardBody className="flex items-center justify-between">
              <div>
                <div className="font-mono text-3xl font-semibold">
                  {isLoading ? <Skeleton className="h-8 w-12" /> : t.value}
                </div>
                <div className="mt-1 text-xs text-muted">{t.label}</div>
              </div>
              <t.icon className="h-5 w-5 text-faint" />
            </CardBody>
          </Card>
        ))}
      </div>

      <Card>
        <CardHeader className="flex items-center justify-between">
          <CardTitle>Recent inspections</CardTitle>
          <Link href="/inspections" className="text-xs text-primary-400 hover:text-primary-300">
            View all
          </Link>
        </CardHeader>
        <CardBody className="p-0">
          {isLoading ? (
            <div className="space-y-3 p-5">
              {Array.from({ length: 4 }).map((_, i) => (
                <Skeleton key={i} className="h-12 w-full" />
              ))}
            </div>
          ) : items.length === 0 ? (
            <div className="flex flex-col items-center gap-3 px-5 py-16 text-center">
              <UploadCloud className="h-8 w-8 text-faint" />
              <p className="text-sm text-muted">No inspections yet.</p>
              <Link href="/inspections/new">
                <Button variant="secondary" size="sm">
                  Run your first detection
                </Button>
              </Link>
            </div>
          ) : (
            <ul className="divide-y divide-border">
              {items.slice(0, 6).map((i) => (
                <li key={i.id}>
                  <Link
                    href={`/inspections/${i.id}`}
                    className="flex items-center justify-between px-5 py-3.5 transition-colors hover:bg-elevated"
                  >
                    <div className="min-w-0">
                      <div className="truncate text-sm font-medium">{i.source_filename}</div>
                      <div className="text-xs text-faint">
                        {new Date(i.created_at).toLocaleString()}
                      </div>
                    </div>
                    <div className="flex items-center gap-2.5">
                      <ReviewBadge status={i.review_status} />
                      <StatusBadge status={i.status} />
                      <ArrowRight className="h-4 w-4 text-faint" />
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </CardBody>
      </Card>
    </div>
  );
}
