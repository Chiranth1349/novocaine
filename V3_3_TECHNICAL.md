# NOVOCAINE v3.3 technical notes

## Data flow

The existing camera loop runs YOLO on each source frame. Its `xyxy` coordinates are clamped to the source frame and exposed as `bbox_x1_px`, `bbox_y1_px`, `bbox_x2_px`, `bbox_y2_px`, `center_x_px`, and `center_y_px`. The annotated MJPEG frame contains the same YOLO box and label. MiDaS Small samples the detection region and reports **relative inverse depth (unitless)** with reliability; physical `z` remains `null`.

Accepted detection events enter the background CSV writer. The in-memory Tracked Data event log and Socket.IO event notification use that same accepted event, so rapid duplicate frames do not flood history or notifications. History, statistics, training, clustering and advanced analysis read the persistent CSV. CSV schema migration retains unknown legacy columns and writes a complete replacement file atomically. Legacy rows without pixel coordinates remain missing; analytics never derives pixel locations from ambiguous old `x`/`y` fields.

## Analytics calculations

The Statistical Analysis tab reports each numeric column's valid and missing counts, mean, median, extrema, and sample variance and standard deviation when at least two values exist. Correlation and covariance use available pairs and remain unavailable with insufficient observations. The time-series charts aggregate persisted events by minute; empty periods contain no invented events.

Supervised models use a train/test split with median imputation and scaling fitted on training data in a scikit-learn pipeline. Regression requires target variation and reports MAE, MSE, RMSE and R² when defined. Classification requires at least two genuine observed classes and reports accuracy, weighted precision, recall, F1, a confusion matrix and binary ROC/ROC-AUC when valid. Successful experiments save model artifacts and JSONL metadata under `Backend/models/analytics/`. The current single-class drone history cannot support classification.

Clustering scales selected numeric measurements, runs K-Means or hierarchical clustering, then projects them to PC1 and PC2. The page reports cluster sizes and feature means, explained variance, a dendrogram where computed, and silhouette score only when mathematically defined. Clusters indicate measurement similarity, not drone identity or threat level.

Advanced Analysis reports missing values and outliers only when sample counts permit, plus PCA and statistical tests with sample size, assumptions, statistic, p-value and interpretation. Association and test significance do not establish causation. Session observations can be correlated in time, so inferential results are exploratory.

## Optional assistant contract

`GET /api/analytics/assistant/status` reports only whether backend configuration exists. `POST /api/analytics/assistant` accepts `{ "question": "..." }` and sends the question and current CSV summary to `NOVOCAINE_LLM_API_URL` with `NOVOCAINE_LLM_API_KEY` as a bearer token. It expects a JSON answer in `answer`, `response`, `text`, or an OpenAI-style `choices[0].message.content`, and returns `{ "answer": "..." }`. The endpoint is optional; missing configuration returns HTTP 501. Credentials remain server-side. Provider answers must be treated as generated text, not verified measurements.

## Runtime and limitations

`GET /api/system-info` reads process uptime, Python and installed package versions, CPU and RAM, camera and model states, storage and training asset presence, and hardware integration labels. LiDAR, ESP32, servo and flight control have no verified active integration. The root `npm run dev` launcher and trained model location are unchanged.

Stage 2 is **Implemented — partially verified; browser verification pending**. See [STAGE2_VERIFICATION.md](STAGE2_VERIFICATION.md) for the genuine historical coordinate response and the live camera/browser limitations. No visual browser verification or current live detection is claimed.
