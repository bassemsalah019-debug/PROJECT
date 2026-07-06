"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { UserPlus } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api/client";
import { useUsers } from "@/lib/api/hooks";
import { useAuth } from "@/lib/auth-context";
import type { Role, User } from "@/lib/types";

const ROLES: Role[] = ["interpreter", "reviewer", "admin"];

export default function AdminUsersPage() {
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";
  const { data, isLoading, error } = useUsers(!!isAdmin);
  const qc = useQueryClient();

  const [form, setForm] = useState({
    email: "",
    password: "",
    full_name: "",
    role: "interpreter" as Role,
  });

  const create = useMutation({
    mutationFn: () =>
      api.post<User>("/users", { ...form, full_name: form.full_name || null }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["users"] });
      setForm({ email: "", password: "", full_name: "", role: "interpreter" });
    },
  });

  if (!isAdmin) {
    return <p className="text-sm text-muted">Admin access required.</p>;
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <h2 className="font-display text-2xl font-bold tracking-tight">Users</h2>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Accounts</CardTitle>
          </CardHeader>
          <CardBody className="p-0">
            {isLoading ? (
              <div className="space-y-2 p-5">
                {Array.from({ length: 3 }).map((_, i) => (
                  <Skeleton key={i} className="h-10 w-full" />
                ))}
              </div>
            ) : error ? (
              <p className="px-5 py-8 text-sm text-danger">Failed to load users.</p>
            ) : (
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border text-left text-xs uppercase tracking-wide text-faint">
                    <th className="px-5 py-3 font-medium">Email</th>
                    <th className="px-5 py-3 font-medium">Role</th>
                    <th className="px-5 py-3 font-medium">Active</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {(data ?? []).map((u) => (
                    <tr key={u.id}>
                      <td className="px-5 py-3 font-medium">{u.email}</td>
                      <td className="px-5 py-3 capitalize text-accent-400">{u.role}</td>
                      <td className="px-5 py-3 text-muted">{u.is_active ? "Yes" : "No"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </CardBody>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Add user</CardTitle>
          </CardHeader>
          <CardBody className="space-y-3">
            <div>
              <Label>Email</Label>
              <Input
                type="email"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
              />
            </div>
            <div>
              <Label>Password</Label>
              <Input
                type="password"
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
              />
            </div>
            <div>
              <Label>Full name</Label>
              <Input
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              />
            </div>
            <div>
              <Label>Role</Label>
              <select
                value={form.role}
                onChange={(e) => setForm({ ...form, role: e.target.value as Role })}
                className="h-10 w-full rounded-lg border border-border bg-base px-3 text-sm capitalize focus-visible:border-primary-500 focus-visible:outline-none"
              >
                {ROLES.map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </select>
            </div>
            {create.error && (
              <p className="text-sm text-danger">
                {create.error instanceof Error ? create.error.message : "Failed"}
              </p>
            )}
            <Button
              className="w-full"
              loading={create.isPending}
              disabled={!form.email || !form.password}
              onClick={() => create.mutate()}
            >
              <UserPlus className="h-4 w-4" /> Create user
            </Button>
          </CardBody>
        </Card>
      </div>
    </div>
  );
}
