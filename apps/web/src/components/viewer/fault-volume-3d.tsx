"use client";

import { OrbitControls } from "@react-three/drei";
import { Canvas } from "@react-three/fiber";
import { useEffect, useMemo } from "react";
import * as THREE from "three";

import type { Volume3D } from "@/lib/types";

/** Probability ramp: deep blue -> cyan -> amber -> fault red. */
const STOPS: [number, number, number][] = [
  [0.12, 0.23, 0.54],
  [0.13, 0.83, 0.93],
  [0.98, 0.75, 0.14],
  [1.0, 0.3, 0.43],
];

function ramp(t: number): [number, number, number] {
  const x = Math.max(0, Math.min(1, t)) * (STOPS.length - 1);
  const i = Math.min(STOPS.length - 2, Math.floor(x));
  const f = x - i;
  const a = STOPS[i]!;
  const b = STOPS[i + 1]!;
  return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f];
}

/**
 * Build the point cloud for all voxels at or above `threshold`. Runs in the
 * browser, so dragging the threshold re-filters instantly without any server
 * round-trip. Volume is C-order: index = (i*H + j)*W + k.
 */
function useFaultPoints(volume: Volume3D, threshold: number): THREE.Points | null {
  return useMemo(() => {
    const [D, H, W] = volume.shape;
    if (!D || !H || !W) return null;
    const cut = Math.round(threshold * 255);
    const data = volume.data;

    const pos: number[] = [];
    const col: number[] = [];
    const cx = D / 2;
    const cy = H / 2;
    const cz = W / 2;

    let idx = 0;
    for (let i = 0; i < D; i++) {
      for (let j = 0; j < H; j++) {
        for (let k = 0; k < W; k++, idx++) {
          const v = data[idx]!;
          if (v < cut) continue;
          // x: inline, z: crossline, y: -time (depth downward)
          pos.push(i - cx, -(k - cz), j - cy);
          const [r, g, b] = ramp(v / 255);
          col.push(r, g, b);
        }
      }
    }
    if (pos.length === 0) return null;

    const geom = new THREE.BufferGeometry();
    geom.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    geom.setAttribute("color", new THREE.Float32BufferAttribute(col, 3));
    const mat = new THREE.PointsMaterial({
      vertexColors: true,
      size: 0.9,
      sizeAttenuation: true,
      transparent: true,
      opacity: 0.9,
    });
    return new THREE.Points(geom, mat);
  }, [volume, threshold]);
}

function Scene({ volume, threshold }: { volume: Volume3D; threshold: number }) {
  const points = useFaultPoints(volume, threshold);
  const [D, H, W] = volume.shape;
  const maxDim = Math.max(D, H, W) || 1;
  const scale = 12 / maxDim;

  useEffect(() => {
    return () => {
      points?.geometry.dispose();
      (points?.material as THREE.Material | undefined)?.dispose();
    };
  }, [points]);

  return (
    <>
      <ambientLight intensity={0.8} />
      <group scale={scale}>
        {/* survey bounding box for spatial context */}
        <lineSegments>
          <edgesGeometry args={[new THREE.BoxGeometry(D, W, H)]} />
          <lineBasicMaterial color="#2b3441" />
        </lineSegments>
        {points && <primitive object={points} />}
      </group>
      <OrbitControls enableDamping dampingFactor={0.1} />
    </>
  );
}

export function FaultVolume3D({
  volume,
  threshold,
}: {
  volume: Volume3D;
  threshold: number;
}) {
  return (
    <Canvas
      camera={{ position: [16, 10, 18], fov: 45 }}
      gl={{ antialias: true }}
      style={{ background: "transparent" }}
      dpr={[1, 2]}
    >
      <Scene volume={volume} threshold={threshold} />
    </Canvas>
  );
}
