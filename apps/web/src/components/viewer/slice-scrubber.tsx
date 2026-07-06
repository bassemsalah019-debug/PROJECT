"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { slicePath } from "@/lib/api/hooks";
import { api } from "@/lib/api/client";
import { cn } from "@/lib/utils";

const AXES = [
  { value: 0, label: "Inline" },
  { value: 1, label: "Crossline" },
  { value: 2, label: "Timeslice" },
];

async function loadBitmap(path: string): Promise<ImageBitmap> {
  const res = await api.raw(path);
  return createImageBitmap(await res.blob());
}

export function SliceScrubber({
  inspectionId,
  shape,
  threshold,
}: {
  inspectionId: string;
  shape: [number, number, number];
  threshold: number;
}) {
  const [axis, setAxis] = useState(0);
  const [index, setIndex] = useState(() => Math.floor((shape[axis] ?? 1) / 2));
  const [loading, setLoading] = useState(true);

  const canvasRef = useRef<HTMLCanvasElement>(null);
  const seisRef = useRef<ImageBitmap | null>(null);
  const probDataRef = useRef<{ data: Uint8ClampedArray; w: number; h: number } | null>(null);

  const max = Math.max(0, (shape[axis] ?? 1) - 1);

  // Redraw seismic + fault overlay using cached pixels (instant on threshold drag).
  const redraw = useCallback(() => {
    const canvas = canvasRef.current;
    const seis = seisRef.current;
    const prob = probDataRef.current;
    if (!canvas || !seis || !prob) return;

    canvas.width = seis.width;
    canvas.height = seis.height;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    ctx.drawImage(seis, 0, 0);

    const cut = Math.round(threshold * 255);
    const overlay = ctx.createImageData(prob.w, prob.h);
    const od = overlay.data;
    const pd = prob.data;
    for (let p = 0, q = 0; p < pd.length; p += 4, q += 4) {
      if (pd[p]! >= cut) {
        od[q] = 255; // fault red #FF4D6D
        od[q + 1] = 77;
        od[q + 2] = 109;
        od[q + 3] = 165; // ~0.65 alpha
      }
    }
    const tmp = document.createElement("canvas");
    tmp.width = prob.w;
    tmp.height = prob.h;
    tmp.getContext("2d")!.putImageData(overlay, 0, 0);
    ctx.drawImage(tmp, 0, 0);
  }, [threshold]);

  // Fetch both slices when axis/index changes.
  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    (async () => {
      try {
        const [seis, probBmp] = await Promise.all([
          loadBitmap(slicePath(inspectionId, axis, index, "seismic")),
          loadBitmap(slicePath(inspectionId, axis, index, "prob")),
        ]);
        if (cancelled) return;
        seisRef.current = seis;
        const c = document.createElement("canvas");
        c.width = probBmp.width;
        c.height = probBmp.height;
        const cx = c.getContext("2d")!;
        cx.drawImage(probBmp, 0, 0);
        probDataRef.current = {
          data: cx.getImageData(0, 0, probBmp.width, probBmp.height).data,
          w: probBmp.width,
          h: probBmp.height,
        };
        setLoading(false);
        redraw();
      } catch {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
    // redraw intentionally excluded; it runs after load + via threshold effect
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [inspectionId, axis, index]);

  // Re-composite instantly when threshold changes.
  useEffect(() => {
    redraw();
  }, [threshold, redraw]);

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <div className="flex gap-1.5">
          {AXES.map((a) => (
            <button
              key={a.value}
              onClick={() => {
                setAxis(a.value);
                setIndex(Math.floor((shape[a.value] ?? 1) / 2));
              }}
              className={cn(
                "rounded-md px-2.5 py-1 text-xs font-medium transition-colors",
                axis === a.value
                  ? "bg-primary-500/15 text-primary-300"
                  : "text-muted hover:bg-elevated",
              )}
            >
              {a.label}
            </button>
          ))}
        </div>
        <span className="font-mono text-xs text-faint">
          {AXES[axis]!.label} {index} / {max}
        </span>
      </div>

      <div className="relative grid place-items-center overflow-hidden rounded-lg border border-border bg-black/40">
        <canvas
          ref={canvasRef}
          className="max-h-[420px] w-auto max-w-full"
          style={{ imageRendering: "pixelated" }}
        />
        {loading && (
          <div className="absolute inset-0 grid place-items-center bg-base/40">
            <div className="h-6 w-6 animate-spin rounded-full border-2 border-primary-500 border-t-transparent" />
          </div>
        )}
      </div>

      <input
        type="range"
        min={0}
        max={max}
        value={index}
        onChange={(e) => setIndex(Number(e.target.value))}
        className="w-full accent-[var(--color-primary-500)]"
      />
    </div>
  );
}
