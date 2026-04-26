# European Geo-Ecological Atlas — Frontend

React + TypeScript + Leaflet UI for the European Geo-Ecological Atlas. The contract this app implements lives in [`../ARCHITECTURE.md`](../ARCHITECTURE.md). This README only covers running the app.

## Prerequisites

- Node.js 20+
- npm 10+ (or `pnpm` / `yarn`; commands below use `npm`)
- The backend running on `http://localhost:8000` (or another URL set via `VITE_API_BASE_URL`).

## Install

```bash
npm install
```

## Develop

```bash
npm run dev
```

Vite serves the app at <http://localhost:5173>.

## Build

```bash
npm run build
```

This runs `tsc -b` (strict TypeScript checks) then `vite build`, producing a static bundle in `dist/`.

## Lint

```bash
npm run lint
```

ESLint is configured with `@typescript-eslint/no-explicit-any: error` and `no-console: ["error", { allow: ["warn", "error"] }]`.

## Environment variables

| Name | Purpose | Default |
|---|---|---|
| `VITE_API_BASE_URL` | Base URL of the FastAPI backend | `http://localhost:8000` |

Set it in a `.env.local` file at the frontend root:

```
VITE_API_BASE_URL=https://atlas-api.example.com
```

## Project structure

See [`../ARCHITECTURE.md`](../ARCHITECTURE.md) §1 for the canonical directory tree.
