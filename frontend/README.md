# Frontend

Needs Node 20 or newer.

```
cd frontend
npm install
npm run dev
```

Open the link it prints. Without a backend it shows sample results.

To use the real backend, make a file called `.env.local` in this folder with its address, then restart:

```
VITE_API_URL=http://localhost:8000
```

The app sends each recording to `POST /analyze/details`, described in [backend/README.md](../backend/README.md).
