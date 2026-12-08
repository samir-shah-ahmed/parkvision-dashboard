# Park-VIS
Parking finder project for UC Merced

## UC Merced dashboard redesign

The existing Vue/Vuetify application uses a UC Merced-inspired navy (#002856), blue (#005487), gold (#DAA900), white and neutral gray palette. Parking maps use green for available, red for occupied and gray for unknown. The top-down dashboard now shows four live summary cards and treats missing or stale occupancy as unknown. The public viewer and layout editor share the refreshed palette. No university endorsement is implied.

### Frontend development

```sh
cd frontend
npm ci
npm run build
npm run dev
node --test tests/*
```

The existing backend, routes and database schema are retained. For full application deployment use the existing Dockerfile / compose configuration. The independent ESP32/Jetson prototype is included in `prototypes/secure-edge`; it is not yet integrated with the main backend. See `prototypes/README.md`.

### External assets

The source archive did not include the Git LFS payloads for `models/parking-occupancy.encs`, `models/parking_RCNN_128_square_gopro.pt`, or `fixtures/parkinglot.db`; it contained only unresolved LFS pointers. Supply compatible model weights before enabling inference, and generate or seed a database for local fixtures as needed.

### Verification limitations

The Node map/editor tests were run in the development container. A full Vite build and browser smoke test could not be completed because required npm packages were not available in the offline cache. No physical cameras or Jetson were tested. The main application still has its existing image retention behavior; the dashboard redesign does not establish a privacy guarantee.
