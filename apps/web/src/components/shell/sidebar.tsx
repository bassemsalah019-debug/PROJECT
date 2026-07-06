"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  LayoutDashboard,
  Layers,
  ScrollText,
  UploadCloud,
  Users,
} from "lucide-react";

import { useAuth } from "@/lib/auth-context";
import { cn } from "@/lib/utils";

interface NavItem {
  href: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  roles?: string[];
}

const NAV: NavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/inspections/new", label: "New detection", icon: UploadCloud },
  { href: "/inspections", label: "Inspections", icon: Layers },
  { href: "/admin/users", label: "Users", icon: Users, roles: ["admin"] },
  { href: "/admin/audit", label: "Audit log", icon: ScrollText, roles: ["admin"] },
];

export function Sidebar() {
  const pathname = usePathname();
  const { user } = useAuth();

  return (
    <aside className="flex h-screen w-60 flex-col border-r border-border bg-surface">
      <div className="flex h-16 items-center gap-2.5 border-b border-border px-5">
        <div className="grid h-8 w-8 place-items-center rounded-md bg-primary-500/15 ring-1 ring-primary-500/40">
          <span className="font-display text-lg font-bold text-primary-400">F</span>
        </div>
        <span className="font-display text-base font-semibold tracking-tight">FaultLens</span>
      </div>

      <nav className="flex-1 space-y-1 p-3">
        {NAV.filter((i) => !i.roles || (user && i.roles.includes(user.role))).map((item) => {
          const active = pathname === item.href || pathname.startsWith(item.href + "/");
          const Icon = item.icon;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                active
                  ? "bg-primary-500/12 text-primary-300 ring-1 ring-inset ring-primary-500/25"
                  : "text-muted hover:bg-elevated hover:text-foreground",
              )}
            >
              <Icon className="h-4 w-4" />
              {item.label}
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-border p-3">
        <div className="flex items-center gap-2 rounded-lg px-3 py-2 text-xs text-faint">
          <Activity className="h-3.5 w-3.5 text-accent-500" />
          Assistive interpretation
        </div>
      </div>
    </aside>
  );
}
