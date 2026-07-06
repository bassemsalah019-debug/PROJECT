"use client";

import Link from "next/link";
import { UploadCloud } from "lucide-react";

import { ReviewBadge, StatusBadge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardBody } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useInspections } from "@/lib/api/hooks";

export default function InspectionsPage() {
  const { data, isLoading } = useInspections();
  const items = data ?? [];

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="font-display text-2xl font-bold tracking-tight">Inspections</h2>
          <p className="text-sm text-muted">All fault-detection jobs you can access.</p>
        </div>
        <Link href="/inspections/new">
          <Button>
            <UploadCloud className="h-4 w-4" /> New detection
          </Button>
        </Link>
      </div>

      <Card>
        <CardBody className="p-0">
          {isLoading ? (
            <div className="space-y-3 p-5">
              {Array.from({ length: 6 }).map((_, i) => (
                <Skeleton key={i} className="h-12 w-full" />
              ))}
            </div>
          ) : items.length === 0 ? (
            <p className="px-5 py-16 text-center text-sm text-muted">No inspections yet.</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-left text-xs uppercase tracking-wide text-faint">
                  <th className="px-5 py-3 font-medium">Volume</th>
                  <th className="px-5 py-3 font-medium">Status</th>
                  <th className="px-5 py-3 font-medium">Review</th>
                  <th className="px-5 py-3 font-medium">Fault %</th>
                  <th className="px-5 py-3 font-medium">Created</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {items.map((i) => (
                  <tr key={i.id} className="transition-colors hover:bg-elevated">
                    <td className="px-5 py-3">
                      <Link href={`/inspections/${i.id}`} className="font-medium hover:text-primary-300">
                        {i.source_filename}
                      </Link>
                    </td>
                    <td className="px-5 py-3">
                      <StatusBadge status={i.status} />
                    </td>
                    <td className="px-5 py-3">
                      <ReviewBadge status={i.review_status} />
                    </td>
                    <td className="px-5 py-3 font-mono text-muted">
                      {i.fault_fraction != null ? `${(i.fault_fraction * 100).toFixed(2)}%` : "—"}
                    </td>
                    <td className="px-5 py-3 text-faint">
                      {new Date(i.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </CardBody>
      </Card>
    </div>
  );
}
