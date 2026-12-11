# MathMax — AI-Powered Handwritten Mathematics Evaluation

MathMax is an intelligent handwritten mathematics answer-sheet evaluation platform designed to automate step-wise mathematical assessment, identify errors in student solutions, award partial marks using teacher-defined rubrics, and provide personalized academic feedback.

Unlike conventional grading systems that primarily evaluate final answers, MathMax is designed to analyze the mathematical reasoning behind each solution, recognize equivalent expressions, identify calculation and conceptual errors, and account for follow-through mistakes.

The platform follows a human-in-the-loop evaluation architecture in which AI performs the primary assessment while teachers supervise uncertain evaluations, review flagged cases, and retain control over final academic decisions.

## Key Features

### Intelligent Mathematical Evaluation

- Handwritten mathematical expression recognition.
- Dual OCR verification using Gemini and Pix2Text.
- Mathematical expression extraction and LaTeX representation.
- Symbolic mathematical verification using SymPy.
- Step-wise solution analysis.
- Calculation, conceptual and methodological error detection.
- Error propagation and follow-through analysis.
- Rubric-based automatic partial marking.
- Evaluation confidence scoring.
- Human-in-the-loop verification.

The core mathematical evaluation modules are currently under development and will be integrated into the existing application infrastructure.

### Teacher Dashboard

- Secure teacher authentication.
- Subject creation and management.
- Question paper and answer key uploads.
- Examination creation and management.
- Step-wise rubric configuration.
- Custom partial marking instructions.
- Follow-through marking and tolerance configuration.
- Student enrollment management.
- Answer-sheet monitoring.
- Evaluation status tracking.
- Teacher review and authorized result overrides.
- Re-evaluation request management.
- Academic analytics and CSV exports.

### Student Dashboard

- Secure student authentication.
- Subject enrollment through unique join codes.
- Access to available question papers.
- Deadline-based paper categorization.
- Support for examinations without submission deadlines.
- Handwritten answer-sheet uploads in PDF and image formats.
- Evaluation status tracking.
- Access to published marks and available feedback.
- Question-wise performance breakdowns.
- Re-evaluation requests.
- Academic performance tracking.

### Personalized Learning

The planned personalized learning module will use actual evaluation outputs to provide:

- Topic-wise performance analysis.
- Identification of weak mathematical concepts.
- Recurring error pattern analysis.
- Personalized practice recommendations.
- Progress tracking across examinations.
- Targeted feedback for improving mathematical reasoning.

## System Architecture

MathMax follows a modular full-stack architecture that separates application infrastructure from mathematical evaluation.

| Layer | Responsibility |
|---|---|
| Frontend | User interfaces, dashboards, examination management and result visualization |
| Backend | Authentication, authorization, business logic, API management and processing coordination |
| Document Processing | Answer-sheet ingestion, page extraction and preparation |
| OCR Pipeline | Handwritten text and mathematical expression recognition |
| Mathematical Verification | Expression parsing, symbolic verification and step validation |
| Evaluation Engine | Error analysis, rubric application and automatic marking |
| Review Layer | Confidence-based verification and teacher intervention |
| Database | Users, examinations, rubrics, submissions, evaluation results and analytics |

FastAPI acts as the authoritative backend, while Next.js provides the user interface and same-origin API proxying. MongoDB provides persistent storage for academic and application data.

## Evaluation Workflow

### Stage 1 — Teacher Rubric and Instructions

1. Teacher creates an examination.
2. Question paper and answer key are uploaded.
3. Step-wise marking criteria are defined.
4. Partial marking, follow-through rules and mathematical tolerances are configured.
5. Examination information and rubrics are stored in MongoDB.

### Stage 2 — Student Answer Processing

1. Student uploads a handwritten answer sheet.
2. The document is validated and prepared for processing.
3. OpenCV performs image preprocessing, including deskewing, noise removal and contrast enhancement.
4. The document is segmented into relevant pages and question regions.
5. Gemini and Pix2Text independently recognize handwritten mathematical content.
6. OCR outputs are compared for consistency.
7. Uncertain or mismatched OCR results are flagged for teacher review.
8. Recognized mathematical expressions are converted into LaTeX.
9. Expressions are parsed into structured mathematical representations.
10. SymPy verifies mathematical equivalence, intermediate expressions and final answers where applicable.

OCR agreement is treated as a consistency signal rather than proof of mathematical correctness.

### Stage 3 — Evaluation and Marking

1. Analyze the student's solution steps.
2. Identify dependencies between mathematical steps.
3. Detect calculation, conceptual and methodological errors.
4. Analyze error propagation and follow-through mistakes.
5. Apply teacher-defined rubric criteria.
6. Calculate full, partial and follow-through marks.
7. Generate structured evaluation results and feedback.
8. Store evaluation outputs in MongoDB.

### Stage 4 — Final Verification and Results

1. Perform mathematical and rubric consistency checks.
2. Generate evaluation confidence scores.
3. Flag uncertain evaluations for teacher review.
4. Allow authorized teacher corrections and overrides.
5. Generate and publish final evaluation reports.
6. Analyze student performance and recurring errors.
7. Provide personalized learning recommendations.

## Evaluation Principles

MathMax is designed around the following principles:

- **AI-first evaluation:** Automated mathematical assessment is the primary grading mechanism.
- **Step-wise assessment:** Correct intermediate reasoning should receive appropriate credit even when the final answer is incorrect.
- **Mathematical equivalence:** Different valid mathematical representations should not be penalized solely for their formatting.
- **Follow-through marking:** A single early calculation error should not automatically invalidate every subsequent mathematically consistent step.
- **Rubric-driven grading:** Marks must follow teacher-defined criteria rather than unrestricted language model judgments.
- **Human oversight:** Teachers retain authority over uncertain evaluations and final academic decisions.
- **Evaluation transparency:** Marks should be supported by identifiable mathematical steps, rubric criteria and error explanations.
- **No fabricated results:** Submissions remain pending until genuine evaluation outputs are available.

## Technology Stack

| Category | Technologies |
|---|---|
| Frontend | Next.js 16, React 19, JavaScript, Tailwind CSS |
| Backend | Python, FastAPI, Pydantic |
| Database | MongoDB, PyMongo |
| Authentication | JWT, HttpOnly cookies, bcrypt |
| Image Processing | OpenCV |
| OCR | Google Gemini, Pix2Text |
| Mathematical Processing | LaTeX, SymPy |
| AI Assistance | Google Gemini |
| Document Processing | pypdf, pypdfium2 |
| Backend Testing | pytest |
| Frontend Testing | Node.js Test Runner |
| Code Quality | ESLint |
| Version Control | Git, GitHub |

OpenCV preprocessing, OCR, symbolic evaluation and automatic marking represent the intended evaluation stack and are being developed separately from the application infrastructure.

## Authentication and Security

MathMax implements a centralized authentication and authorization architecture.

- FastAPI serves as the sole authentication authority.
- JWT sessions are stored in HttpOnly cookies.
- CSRF protection is enforced for cookie-authenticated mutations.
- Teacher and student permissions are enforced at the backend.
- Next.js server-side route protection validates authenticated sessions.
- Resource ownership is verified before accessing academic records.
- File uploads are validated for supported formats and content.
- Protected file downloads enforce authorization.
- Public registration is restricted to supported user roles.
- Production API documentation exposure is restricted.

Additional production hardening, including authentication rate limiting and server-side JWT revocation, remains planned.

## Repository Structure

```text
MathMax/
├── app/
│   ├── api/
│   ├── auth/
│   ├── components/
│   │   ├── layout/
│   │   ├── student/
│   │   └── teacher/
│   ├── lib/
│   ├── student/
│   ├── teacher/
│   ├── globals.css
│   └── layout.jsx
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── repositories/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── utils/
│   │   └── main.py
│   ├── tests/
│   └── .env.example
│
├── proxy.js
├── next.config.mjs
├── package.json
├── package-lock.json
└── README.md
```

The frontend's retired API routes are retained for compatibility and return HTTP 410. Active backend operations are handled by FastAPI.

## Getting Started

### Prerequisites

- Node.js
- npm
- Python
- MongoDB
- Git

### 1. Clone the Repository

```bash
git clone <repository-url>
cd MathMax
```

### 2. Install Frontend Dependencies

```bash
npm install
```

### 3. Configure the Backend

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment on Windows:

```cmd
.venv\Scripts\activate
```

On Linux or macOS:

```bash
source .venv/bin/activate
```

Install the backend dependencies using the repository's dependency configuration.

Create a backend `.env` file using `backend/.env.example` as the reference. Configure MongoDB, JWT secrets, allowed origins, storage paths and authentication cookie settings.

Ensure MongoDB is running before starting the backend.

### 4. Start the Backend

From the `backend` directory:

```bash
python -m uvicorn app.main:app --reload --port 8000
```

Backend URL:

```text
http://localhost:8000
```

### 5. Configure and Start the Frontend

Return to the repository root.

The frontend uses the following default backend URL:

```text
FASTAPI_URL=http://127.0.0.1:8000
```

This can be overridden through the frontend environment configuration.

Start the development server:

```bash
npm run dev
```

Frontend URL:

```text
http://localhost:3000
```

## Testing and Quality Assurance

MathMax includes automated tests covering authentication, authorization, academic APIs, document ingestion, file validation, database compatibility and frontend business logic.

### Backend Tests

From the repository root:

```bash
python -m pytest backend/tests -q
```

### Frontend Tests

```bash
node --test app/lib/*.test.mjs
```

### Linting

```bash
npm run lint
```

### Production Build

```bash
npm run build
```

### Phase 3.4 Verification Baseline

| Verification | Result |
|---|---|
| Backend tests | 228 passed |
| Frontend unit tests | 7 passed |
| ESLint | 0 errors, 0 warnings |
| Next.js production build | Passed |
| Live MongoDB compatibility tests | Passed |
| Live frontend-to-backend API verification | Passed |
| Browser navigation verification | Passed |

These results represent the reported Phase 3.4 verification baseline and do not constitute verification of the complete AI evaluation pipeline.

## Current Development Status

| Module | Status |
|---|---|
| Backend foundation | Implemented |
| Authentication and authorization | Implemented |
| Teacher and student dashboards | Implemented |
| Subject and enrollment management | Implemented |
| Examination and rubric management | Implemented |
| Question paper and answer key management | Implemented |
| Answer-sheet uploads | Implemented |
| Document ingestion infrastructure | Implemented |
| Processing interfaces | Implemented |
| Automated evaluation integration | Pending |
| OpenCV preprocessing | Teammate-owned development |
| Dual OCR pipeline | Teammate-owned development |
| LaTeX and symbolic verification | Teammate-owned development |
| Step-wise evaluation engine | Teammate-owned development |
| Automatic rubric-based marking | Pending integration |
| Confidence-based teacher review | Pending full integration |
| Results and re-evaluation infrastructure | Implemented |
| AI-driven personalized learning | Planned |
| Production deployment | Planned |

New answer-sheet submissions remain pending automated evaluation until the evaluation engine is connected. The application does not generate fabricated marks, feedback or confidence scores.

## Development Roadmap

- [x] Backend foundation and database architecture
- [x] Examination and rubric management
- [x] Document ingestion and processing infrastructure
- [x] Authentication unification
- [x] Academic API consolidation
- [x] Secure session management and route protection
- [x] Regression and legacy cleanup
- [ ] End-to-end evaluation lifecycle integration
- [ ] OpenCV and dual OCR pipeline integration
- [ ] Mathematical expression and SymPy verification integration
- [ ] Step-wise error analysis and automatic marking
- [ ] Confidence-based verification and teacher review
- [ ] Comprehensive evaluation reports
- [ ] Personalized learning and advanced analytics
- [ ] End-to-end system validation
- [ ] Production deployment

## Project Vision

MathMax aims to bridge the gap between traditional answer-based assessment and intelligent reasoning-based mathematical evaluation.

By combining handwritten expression recognition, symbolic mathematics, structured evaluation, rubric-based marking and human oversight, MathMax seeks to make mathematical assessment more consistent, transparent, scalable and educationally meaningful.

The objective is not to replace teachers, but to reduce repetitive grading work while enabling teachers to focus on student understanding, complex evaluation decisions and personalized academic support.

---

**MathMax — Evaluating the reasoning, not just the answer.**