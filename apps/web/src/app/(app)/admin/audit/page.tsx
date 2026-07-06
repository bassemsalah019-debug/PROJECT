"use client";

import { Card, CardBody, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useAudit } from "@/lib/api/hooks";
import { useAuth } from "@/lib/auth-context";

export default function AuditPage() {
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";
  const { data, isLoading, error } = useAudit(!!isAdmin);

  if (!isAdmin) return <p className="text-sm text-muted">Admin access required.</p>;

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <h2 className="font-display text-2xl font-bold tracking-tight">Audit log</h2>
      <Card>
        <CardHeader>
          <CardTitle>Recent activity</CardTitle>
        </CardHeader>
        <CardBody className="p-0">
          {isLoading ? (
            <div className="space-y-2 p-5">
              {Array.from({ length: 6 }).map((_, i) => (
                <Skeleton key={i} className="h-9 w-full" />
              ))}
            </div>
          ) : error ? (
            <p className="px-5 py-8 text-sm text-danger">Failed to load audit log.</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-left text-xs uppercase tracking-wide text-faint">
                  <th className="px-5 py-3 font-medium">Action</th>
                  <th className="px-5 py-3 font-medium">Target</th>
                  <th className="px-5 py-3 font-medium">When</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {(data ?? []).map((e) => (
                  <tr key={e.id}>
                    <td className="px-5 py-3 font-mono text-accent-400">{e.action}</td>
                    <td className="px-5 py-3 text-muted">
                      {e.target_type ? `${e.target_type}:${e.target_id?.slice(0, 8)}` : "—"}
                    </td>
                    <td className="px-5 py-3 text-faint">
                      {new Date(e.created_at).toLocaleString()}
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
