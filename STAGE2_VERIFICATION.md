# Stage 2 verification — NOVOCAINE v3.3

Status: **Implemented — partially verified; browser verification pending**.

On 16 December 2026, the existing root `npm run dev` command started Vite at `http://localhost:5173` and Flask at `http://127.0.0.1:5000`. The camera delivered 640 × 480 frames, but `/api/detection` returned `"detections": []` throughout the observed window. No current live numerical response or visible bounding box was verified during this run.

The real `/api/history?limit=500` response contained a persisted YOLO detection with ID `27be7a03d897466bac1ec7f103d4b83a`, class `drone`, confidence `44.8%`, source frame `640 × 480` pixels, box `(37.778133392333984, 228.92799377441406, 640.0, 480.0)` pixels and centre `(338.889066696167, 354.46399688720703)` pixels. It also recorded relative inverse depth `702.02417` (unitless) and reliability `0.89`. This is historical production data, not a controlled fixture or current live detection.

The CSV contained 1,280 records: 390 with pixel coordinates and 890 legacy records without them. Legacy values remain absent and the UI renders `Unavailable` for missing coordinates.

The browser automation service could not connect (`native pipe` missing), so visual checks of Mission Overview, Live Feed, Tracked Data, History, and video box alignment remain pending. Source review confirms the annotated boxes are drawn into the frame, while the React video uses `object-fit: contain`.

Executed checks: 2 geometry tests passed; 4 persistence tests passed; frontend ESLint passed; TypeScript and Vite production build passed. No synthetic detection was written to production CSV.
