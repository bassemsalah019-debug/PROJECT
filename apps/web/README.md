# FaultLens Web

Premium Next.js (App Router, TypeScript) client for FaultLens.

## Stack
- **Next.js 15** + React 19 (App Router, Server Components)
- **Tailwind CSS v4** — design tokens live in [`src/app/globals.css`](src/app/globals.css) (`@theme`)
- **Framer Motion** — page/route transitions, micro-interactions (M3)
- **React Three Fiber / Three.js** — the interactive 3D fault viewer (M3)
- **TanStack Query** — job polling + SSE status (M1/M3)
- **openapi-typescript** — types generated from the FastAPI OpenAPI schema (end-to-end type safety)

## Develop
```bash
npm install
npm run dev          # http://localhost:3000  (proxies /api/* to the API)
```
Set `FAULTLENS_API_URL` (default `http://localhost:8000`) to point at the backend.

## Type-safe API client
With the API running:
```bash
npm run gen:api      # writes src/lib/api/schema.d.ts from /api/v1/openapi.json
```

## Design system
Dark-first. Fonts: Space Grotesk (display), Inter (body), JetBrains Mono (numerics).
Signature colour is **fault red** (`text-fault-500`), carried from the original demo's
fault overlay. See `globals.css` for the full token set.
