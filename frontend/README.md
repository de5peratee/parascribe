# Parascribe web

React 19 + TypeScript UI for Parascribe. Vite, Tailwind CSS 4, and shadcn/ui primitives. Display type is Literata; interface type is Golos Text.

```bash
npm install
npm run dev
```

Development runs on `http://localhost:5173` and proxies `/api` to the API on port 8000. For the FastAPI-served build:

```bash
npm run build
```

The output in `dist` is copied into the API image and served at `/`.
