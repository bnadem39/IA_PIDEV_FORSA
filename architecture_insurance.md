# Architecture Document — Credit Insurance AI System

Version: 1.0
Date: 2026-03-01

## 1. Executive Summary

- Purpose: Define the technical architecture of a Credit Insurance AI System that assists agents in rating credit requests based on medical reports. The AI provides a recommendation — either a numeric risk rating (0.5–3.5) or the token `REJECT`. The agent retains final decision authority.
- High-level design: The system integrates a Spring Boot backend (port 8089) for business logic and persistence, a Python AI microservice for document processing and LLM orchestration, LM Studio as the OpenAI-compatible LLM execution engine (local), and MySQL for persistent storage. Services are orchestrated with Docker Compose.

## 2. Global System Architecture

### Spring Boot Backend (port 8089)
- Responsibilities:
  - Provide REST APIs and agent UI endpoints for upload, analysis trigger, status, and decision capture.
  - Persist credit requests, file metadata, analyses, `ScoreResult` history, users, roles, and audit logs in MySQL.
  - Enforce authentication (JWT) and role-based access control (only AGENT role may trigger analysis).
  - Coordinate file storage to a secure shared volume and call the Python AI microservice for analysis.

### Python AI Microservice
- Responsibilities:
  - Fetch uploaded files or receive extracted text from backend.
  - Perform OCR (for images/scanned PDFs) and PDF text extraction.
  - Preprocess and redact/minimize PHI, tag medical entities, and build a strict LLM prompt.
  - Call LM Studio with deterministic settings and validate rigid output format.
  - If `REJECT` is produced, issue a second controlled LLM call to obtain a concise risk-report fragment explaining the medical grounds for rejection, and persist that fragment as part of the analysis artifact.
  - Return validated result to backend and store intermediate artifacts securely (temporary or permanent depending on retention policy).

### LM Studio (OpenAI-compatible LLM)
- Role: Execute model runs requested by the Python service and return exactly one token: a numeric rating (0.5–3.5) or `REJECT`. No JSON or explanatory text may be returned in the same call.

### MySQL Database
- Role: Persistent storage for requests, file metadata, analyses, score history, users, roles, and audit logs. Enforce encryption for PHI columns and retention policies.

### Docker & Orchestration
- Role: `docker-compose` orchestrates `backend`, `ai-service`, `mysql`, and optionally a local `lm-studio` service or proxy. Uses an internal network and named volumes for uploads and persistent data.

### Architecture (ASCII)

```
  +------------+        +-------------------+        +-------------+
  | Agent UI   | <----> | Spring Boot       | <----> |   MySQL     |
  | (browser)  |        | Backend (8089)    |        | (persistent)|
  +------------+        +-------------------+        +-------------+
        |                         |
        | upload / trigger        | REST
        v                         v
  +----------------+        +-------------------+
  | Secure Volume  | <----> | Python AI Service | <----> [LM Studio]
  | (uploads)      |        | (ai-service)      |        (LLM engine)
  +----------------+        +-------------------+
```

## 3. Detailed AI Processing Pipeline

This section documents the step-by-step processing pipeline from file upload to final persistence.

1. File upload
   - Agent uploads a medical report (PDF or image) via backend endpoint `/requests/{id}/upload`.
   - Backend validates MIME type and size, stores metadata in MySQL, and writes the file to the secure `uploads` volume with a UUID filename. An `analysis` row is created with status `UPLOADED`.

2. OCR (image/scanned PDF)
   - The Python AI service reads the file. If image or scanned PDF, run OCR with configured engine. Capture OCR confidence metrics; mark low-confidence segments.

3. PDF text extraction
   - For digital PDFs, extract selectable text using a robust extractor that preserves reading order and removes layout noise.

4. Text preprocessing
   - Normalize whitespace and encoding, remove or mask unnecessary PHI, perform sentence segmentation, run medical entity tagging (conditions, dates, severity indicators), and compute flags (e.g., `low_ocr_confidence`).

5. Prompt construction
   - Build a strict prompt embedding the business rule mapping and the preprocessed text. The prompt instructs LM Studio to output ONLY one token: a numeric rating between 0.5 and 3.5, or the word `REJECT`.
   - If `REJECT` is expected or detected, the Python service will perform a second LLM call to get a concise rejection report fragment (short paragraph) to be attached to the analysis.

6. LLM call
   - Call LM Studio over internal network with deterministic parameters (low temperature, constrained `max_tokens`). Receive a single-line response.

7. Output validation
   - Validate the response strictly: accept only (a) `REJECT` OR (b) a numeric string representing a float in the inclusive range [0.5, 3.5].
   - Any deviation triggers the invalid-output handling procedure.

8. Result return
   - Return validated result to backend: `{ request_id, ai_result: (REJECT | numeric), analysis_id, flags }`.

9. Agent validation
   - Backend notifies agent. Agent reviews the original document, extracted entities, AI suggestion, and (if REJECT) the generated report fragment.
   - Agent decides: accept, override, or annotate. Agent decision is required to finalize state.

10. Final persistence
   - On agent finalization, persist `ScoreResult`, final analysis, associated report fragment (if any), and immutable audit log entries in MySQL.

## 4. Service Responsibilities Separation

- Backend: business logic, persistence, authentication/authorization, file management, UI endpoints, and orchestration. Does not perform model analysis.
- AI service: document processing (OCR/PDF extraction), prompt construction, LLM orchestration, output validation, and generation of analysis artifacts. Does not write final decisions to `ScoreResult` table.
- LM Studio: LLM engine only — returns raw token output; does not perform business persistence.
- Agent: human decision authority; reviews AI suggestions and executes final accept/override operation. All agent actions are recorded.

## 5. Data Flow Diagram (ASCII)

```
Agent UI
  |
  |--(1) Upload file--> Backend -> persist metadata -> store file -> status UPLOADED
  |
  |--(2) Trigger analysis --> Backend -> POST /analyze -> Python AI service
                                     |
                                     |--(3) Fetch file -> OCR/PDF extraction -> preprocess
                                     |--(4) Build prompt -> call LM Studio
                                     |<--(5) Token result (REJECT | number)
                                     |--(6) Validate & store analysis artifact
                                     |--(7) POST validated result back -> Backend
  |
  |<--(8) Notify agent: PENDING_REVIEW (AI suggestion + artifacts)
  |--(9) Agent decision -> Backend persists final ScoreResult -> MySQL
```

## 6. Security Architecture

- JWT Authentication: short-lived access tokens with refresh tokens. Enforce TLS on all endpoints.
- Service-to-service authentication: use mTLS or signed service tokens/JWT for Backend↔AI Service communications. Protect LM Studio with API keys and restrict its network access to internal network.
- RBAC: `AGENT` role can upload files and trigger analyses. `SYSTEM_ADMIN` manages configuration. Enforce role checks server-side.
- Medical data privacy:
  - Minimize PHI retention and redact IDs where not needed.
  - Use disk encryption for volumes and column-level encryption for sensitive DB fields.
  - Implement data retention and deletion policies.
- Secure file storage:
  - Use a secure volume with access limited to backend/ai-service users.
  - Filenames are UUIDs, original filenames stored only as metadata with restricted access.
  - Scan uploads for malware on ingest.
- Input validation:
  - Validate MIME type, file size, and enforce maximum extracted text length.
- Output validation:
  - Strict validator in AI service that only accepts `REJECT` or numbers in [0.5,3.5].
- Logging strategy:
  - Structured logs without raw medical text. Record invocation IDs, flags, and validation outcomes. Store sensitive content only in encrypted artifact storage with strict access controls.

## 7. Error Handling Strategy

- LM Studio unavailable:
  - Healthchecks and timeouts. If unavailable, mark analysis `LM_UNAVAILABLE`, inform agent, and queue for retry or manual review. Alert ops.
- Invalid LLM output:
  - Retry policy with adjusted prompt/parameters up to N retries. If still invalid, mark `INVALID_LLM_OUTPUT` and surface to agent with secure debug artifact.
- Timeout:
  - Per-call timeouts; on timeout mark `TIMEOUT` and allow agent to re-trigger or escalate for manual review.
- OCR failure:
  - If OCR confidence below threshold, annotate `LOW_OCR_CONFIDENCE` and require manual review. Optionally allow agent to submit corrected text.
- Backend failure:
  - Use idempotent triggers and transactional state transitions. On failure, allow safe retry and preserve audit trail.
- Agent override:
  - Always allowed; require justification for overrides of `REJECT` and log for compliance.

Fallback strategy summary:
- Primary: validated automated suggestion.
- Secondary: retry LLM with stricter settings.
- Tertiary: queue for asynchronous processing or manual review.

## 8. Docker Architecture

- Services (compose-level):
  - `backend` (Spring Boot) -> `ports: 8089:8089` ; env: DB_URL, JWT_SECRET, AI_SERVICE_URL ; volumes: `uploads` (r/w).
  - `ai-service` (Python) -> env: LM_URL, LM_API_KEY, OCR_CONFIG ; volumes: `uploads` (r), `artifacts` (rw).
  - `mysql` -> volumes: `mysql_data` ; env: MYSQL_ROOT_PASSWORD etc.
  - Optional `lm-studio` or an internal proxy if co-located.
- Networks: single internal bridge network for inter-service communication. Only `backend` exposes external port 8089.
- Volumes: `uploads`, `artifacts`, `mysql_data`.
- Secrets: Do not store secrets in `docker-compose.yml`; use environment variables injected from secure stores or orchestrator secrets.

## 9. Scalability & Future Improvements

- Horizontal scaling of `ai-service`:
  - Make AI service stateless and use object storage (S3-compatible) for artifacts.
  - Place behind a load balancer; autoscale based on queue depth or CPU.
- Asynchronous processing:
  - Replace synchronous triggers with an event queue (RabbitMQ/Kafka). Backend enqueues job. Worker pool processes asynchronously and notifies backend on completion.
- Message queue integration:
  - Supports retries, dead-letter queues for bad inputs, and rate smoothing for LM Studio.
- Monitoring & observability:
  - Prometheus metrics, Grafana dashboards, and OpenTelemetry tracing (backend → ai-service → lm-studio).
- Audit logging:
  - Immutable append-only audit logs for regulatory compliance exported to SIEM.
- Rate limiting:
  - Enforce per-agent and per-tenant quotas at API gateway or backend.

## 10. Example LLM Prompt Template

The Python service must send a prompt that strictly enforces output rules. The LLM must return exactly one token: either a numeric rating within 0.5–3.5 inclusive or the single word `REJECT`. No JSON, no explanation, and no extra tokens.

Prompt (production-ready):

```
You are a clinical risk assessor for credit insurance. You will receive preprocessed medical text extracted from a medical report. Based on the clinical content, apply the following business rules exactly:

- If evidence indicates a serious or terminal disease (examples: metastatic cancer, terminal-stage disease, severe heart failure with NYHA IV, end-stage organ failure), respond with the single word:
REJECT

- If evidence indicates moderate chronic diseases with ongoing management but materially affecting insurability (examples: uncontrolled diabetes with complications, symptomatic moderate heart failure, severe COPD), respond with a single numeric rating between 2.0 and 3.5 (inclusive). Use lower values for better prognosis within this band.

- If evidence indicates minor health issues or resolved conditions (examples: mild asthma, controlled hypertension without complications, minor injuries), respond with a numeric rating between 1.0 and 2.0 (inclusive).

- If there is no disease or only normal findings, respond with the numeric value:
0.5

Output rules (must be followed strictly):
1. Output exactly one single-line token and nothing else.
2. Valid outputs are:
   - The word: REJECT
   - Or a single numeric value (e.g., 0.5 or 2.2) in the inclusive range 0.5 to 3.5.
3. No additional text, explanations, comments, JSON, or markup.
4. Use a dot `.` as decimal separator (e.g., 1.5). Do not surround the number with quotes or parentheses.

Preprocessed medical text (do not add extraneous content):
<<PREPROCESSED_MEDICAL_TEXT>>
```

Additional operational instruction:
- If you output `REJECT`, the Python service will perform a separate LLM call to obtain a concise risk-report fragment that explains the medical grounds for rejection. That fragment will be attached to the analysis record and visible to the agent but will not be used to auto-approve or auto-decline without agent signoff.

---

### Appendix: Business Rules & Mappings

- Serious diseases → `REJECT`.
- Moderate chronic diseases → numeric rating in range [2.0, 3.5].
- Minor health issues → numeric rating in range [1.0, 2.0].
- No disease → `0.5`.

Operational note (French): si `REJECT`, le service Python demandera au LLM un court rapport d'explication qui sera joint au rapport de scoring et persisté pour l'agent. L'agent garde la décision finale.

---

Document produced by architecture team — contact: architecture@example.com
