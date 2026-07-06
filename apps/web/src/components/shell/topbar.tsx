"use client";

import { LogOut } from "lucide-react";

import { useAuth } from "@/lib/auth-context";

const ROLE_LABEL: Record<string, string> = {
  interpreter: "Interpreter",
  reviewer: "Reviewer",
  admin: "Admin",
};

export function Topbar({ title }: { title: string }) {
  const { user, signOut } = useAuth();

  return (
    <header className="flex h-16 items-center justify-between border-b border-border bg-surface/60 px-6 backdrop-blur">
      <h1 className="font-display text-lg font-semibold tracking-tight">{title}</h1>

      <div className="flex items-center gap-4">
        {user && (
          <div className="text-right">
            <div className="text-sm font-medium text-foreground">{user.email}</div>
            <div className="text-xs text-accent-400">{ROLE_LABEL[user.role] ?? user.role}</div>
          </div>
        )}
        <button
          onClick={signOut}
          className="grid h-9 w-9 place-items-center rounded-lg border border-border text-muted transition-colors hover:bg-elevated hover:text-foreground"
          aria-label="Sign out"
          title="Sign out"
        >
          <LogOut className="h-4 w-4" />
        </button>
      </div>
    </header>
  );
}
