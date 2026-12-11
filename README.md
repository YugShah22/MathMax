# MathMax

MathMax is a teacher-assisted handwritten mathematics assessment app. Teachers manage subjects, examinations, papers, enrollments and manual marks. Students join subjects, submit answer sheets, view graded results and request reevaluation.

## Run locally

Install Node.js 20.9 or newer, Python with pip and MongoDB. Start MongoDB, then open a terminal at the repository root.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item -NoClobber .env.example .env
```

Set a strong random JWT_SECRET_KEY in backend/.env and configure MONGODB_URI and DATABASE_NAME. Start the API from backend with `python -m uvicorn app.main:app --reload`. In a second terminal at the repository root run `npm ci`, then `npm run dev`. Open [MathMax](http://localhost:3000).

## Application behavior

Next.js serves the dashboards and forwards /api/v1 requests to FastAPI. FASTAPI_URL defaults to http://127.0.0.1:8000. Set it before building and when running the frontend if the backend lives elsewhere. FastAPI owns authentication, MongoDB access, file authorization and mutations. Retired Next.js API endpoints return HTTP 410.

The browser uses an HttpOnly session cookie. Mutations send the CSRF cookie value in the X-CSRF-Token header. Use HTTPS and ENVIRONMENT=production in production. Configure ALLOWED_ORIGINS for the deployed frontend and persist the examination and academic upload directories (UPLOAD_DIR and ACADEMIC_UPLOAD_DIR).

Papers can have a deadline or stay open indefinitely. Academic submissions await manual review. Saving question marks publishes the percentage based on total awarded marks divided by total possible marks. Existing MongoDB records and attached files remain readable through their authorized endpoints. New academic files must be uploaded by the user attaching them. Students need approved subject enrollment to submit.

Examination document ingestion supports upload, page preparation and processing status. OCR, mathematical evaluation and automatic grading belong to separate modules. Ingestion success alone does not publish a result.

## Regression checks

From backend run `python -m pytest -q`. The live repository tests require a reachable MongoDB instance and use an isolated test database. Set `MATHMAX_TEST_MONGODB_URI` to use a separate MongoDB instance. From the repository root run:

```powershell
node --test (Get-ChildItem app/lib/*.test.mjs).FullName
npm run lint
npm run build
```

With both servers running, open `/api/v1/health` through the frontend to check the rewrite. Use separate browser profiles for simultaneous teacher and student sessions.
