"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { FileUp, UploadCloud } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/input";
import { useCreateInspection } from "@/lib/api/hooks";
import { cn } from "@/lib/utils";

export default function NewInspectionPage() {
  const router = useRouter();
  const create = useCreateInspection();
  const [file, setFile] = useState<File | null>(null);
  const [overlap, setOverlap] = useState(32);
  const [useAmp, setUseAmp] = useState(true);
  const [smallStrategy, setSmallStrategy] = useState("pad");
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!file) {
      setError("Choose a .npy / .segy / .sgy volume first.");
      return;
    }
    const form = new FormData();
    form.append("file", file);
    form.append("overlap", String(overlap));
    form.append("use_amp", String(useAmp));
    form.append("small_strategy", smallStrategy);
    try {
      const insp = await create.mutateAsync(form);
      router.push(`/inspections/${insp.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h2 className="font-display text-2xl font-bold tracking-tight">New detection</h2>
        <p className="text-sm text-muted">
          Upload a seismic volume. It is tiled into 128³ patches, run through the 3D U-Net, and
          stitched back to the original shape.
        </p>
      </div>

      <form onSubmit={onSubmit}>
        <Card>
          <CardHeader>
            <CardTitle>Seismic volume</CardTitle>
          </CardHeader>
          <CardBody className="space-y-6">
            <label
              onDragOver={(e) => {
                e.preventDefault();
                setDragging(true);
              }}
              onDragLeave={() => setDragging(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragging(false);
                if (e.dataTransfer.files?.[0]) setFile(e.dataTransfer.files[0]);
              }}
              className={cn(
                "flex cursor-pointer flex-col items-center gap-3 rounded-xl border-2 border-dashed px-6 py-12 text-center transition-colors",
                dragging
                  ? "border-primary-500 bg-primary-500/5"
                  : "border-border-strong hover:border-primary-500/60 hover:bg-elevated",
              )}
            >
              <input
                type="file"
                accept=".npy,.segy,.sgy"
                className="hidden"
                onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              />
              {file ? (
                <>
                  <FileUp className="h-8 w-8 text-primary-400" />
                  <div className="font-medium">{file.name}</div>
                  <div className="text-xs text-faint">
                    {(file.size / 1e6).toFixed(1)} MB · click to replace
                  </div>
                </>
              ) : (
                <>
                  <UploadCloud className="h-8 w-8 text-faint" />
                  <div className="font-medium">Drop a volume here, or click to browse</div>
                  <div className="text-xs text-faint">.npy · .segy · .sgy</div>
                </>
              )}
            </label>

            <div className="grid gap-5 sm:grid-cols-2">
              <div>
                <Label>Tile overlap: {overlap}</Label>
                <input
                  type="range"
                  min={0}
                  max={64}
                  step={8}
                  value={overlap}
                  onChange={(e) => setOverlap(Number(e.target.value))}
                  className="w-full accent-[var(--color-primary-500)]"
                />
              </div>
              <div>
                <Label>If smaller than 128³</Label>
                <div className="flex gap-2">
                  {["pad", "resize"].map((s) => (
                    <button
                      key={s}
                      type="button"
                      onClick={() => setSmallStrategy(s)}
                      className={cn(
                        "flex-1 rounded-lg border px-3 py-2 text-sm capitalize transition-colors",
                        smallStrategy === s
                          ? "border-primary-500 bg-primary-500/10 text-primary-300"
                          : "border-border text-muted hover:bg-elevated",
                      )}
                    >
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            <label className="flex items-center gap-3 text-sm">
              <input
                type="checkbox"
                checked={useAmp}
                onChange={(e) => setUseAmp(e.target.checked)}
                className="h-4 w-4 accent-[var(--color-primary-500)]"
              />
              Mixed precision (AMP) on GPU — faster, less memory
            </label>

            {error && (
              <p className="rounded-lg bg-danger/10 px-3 py-2 text-sm text-danger">{error}</p>
            )}

            <Button type="submit" className="w-full" size="lg" loading={create.isPending}>
              Run fault detection
            </Button>
          </CardBody>
        </Card>
      </form>
    </div>
  );
}
