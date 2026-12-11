"""
Integration tests for Migrated Academic API routes:
- /api/v1/subjects
- /api/v1/papers
- /api/v1/submissions
- /api/v1/enrollments
- /api/v1/reevaluations
- /api/v1/results
- /api/v1/analytics
- /api/v1/export/csv
- /api/v1/upload
"""
from __future__ import annotations

import io
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
import pytest


@pytest.fixture
def teacher_auth(client: TestClient) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"name": "Prof Euler", "email": "euler@mathmax.io", "password": "Password123!", "role": "teacher"},
    )
    assert res.status_code == 201
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def student_auth(client: TestClient) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"name": "Ada Lovelace", "email": "ada@mathmax.io", "password": "Password123!", "role": "student"},
    )
    assert res.status_code == 201
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def other_teacher_auth(client: TestClient) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"name": "Prof Gauss", "email": "gauss@mathmax.io", "password": "Password123!", "role": "teacher"},
    )
    assert res.status_code == 201
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def other_student_auth(client: TestClient) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"name": "Carl Jacobi", "email": "jacobi@mathmax.io", "password": "Password123!", "role": "student"},
    )
    assert res.status_code == 201
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# ── Subjects ──────────────────────────────────────────────────────────────────

def test_subject_lifecycle(client: TestClient, teacher_auth: dict[str, str], student_auth: dict[str, str]):
    # Student cannot create subject
    res = client.post("/api/v1/subjects", json={"name": "Linear Algebra", "color": "#10b981"}, headers=student_auth)
    assert res.status_code == 403

    # Teacher creates subject
    res = client.post("/api/v1/subjects", json={"name": "Linear Algebra", "color": "#10b981"}, headers=teacher_auth)
    assert res.status_code == 201
    sub_data = res.json()["subject"]
    assert sub_data["name"] == "Linear Algebra"
    assert sub_data["color"] == "#10b981"
    assert "LIN-" in sub_data["joinCode"]
    sub_id = sub_data["id"]

    # Teacher lists subjects
    res = client.get("/api/v1/subjects", headers=teacher_auth)
    assert res.status_code == 200
    subs = res.json()["subjects"]
    assert len(subs) >= 1
    found = [s for s in subs if s["id"] == sub_id][0]
    assert found["name"] == "Linear Algebra"
    assert found["paperCount"] == 0
    assert found["enrolledCount"] == 0
    assert found["pendingCount"] == 0

    # Teacher updates subject
    res = client.patch(f"/api/v1/subjects/{sub_id}", json={"name": "Advanced Linear Algebra", "color": "#2563eb"}, headers=teacher_auth)
    assert res.status_code == 200
    assert res.json()["subject"]["name"] == "Advanced Linear Algebra"
    assert res.json()["subject"]["color"] == "#2563eb"


# ── Papers & Code Gen ────────────────────────────────────────────────────────

def test_paper_lifecycle(client: TestClient, teacher_auth: dict[str, str], student_auth: dict[str, str]):
    # Create subject
    res = client.post("/api/v1/subjects", json={"name": "Calculus", "color": "#7c3aed"}, headers=teacher_auth)
    sub_id = res.json()["subject"]["id"]

    # Create paper
    dl = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
    res = client.post(
        "/api/v1/papers",
        json={"subjectId": sub_id, "title": "Midterm Exam", "deadline": dl},
        headers=teacher_auth,
    )
    assert res.status_code == 201
    p_data = res.json()["paper"]
    assert p_data["title"] == "Midterm Exam"
    assert "CAL-ME-01" in p_data["code"]
    paper_id = p_data["id"]

    # Teacher lists papers
    res = client.get(f"/api/v1/papers?subjectId={sub_id}", headers=teacher_auth)
    assert res.status_code == 200
    papers = res.json()["papers"]
    assert len(papers) == 1
    assert papers[0]["id"] == paper_id
    assert papers[0]["submissionCount"] == 0

    # Lookup paper by code
    res = client.get(f"/api/v1/papers/lookup?code={p_data['code']}", headers=student_auth)
    assert res.status_code == 200
    lookup = res.json()["paper"]
    assert lookup["id"] == paper_id
    assert lookup["title"] == "Midterm Exam"
    assert lookup["subject"] == "Calculus"

    # Update paper
    new_dl = (datetime.now(timezone.utc) + timedelta(days=10)).isoformat()
    res = client.patch(
        f"/api/v1/papers/{paper_id}",
        json={"title": "Midterm Exam Revised", "deadline": new_dl},
        headers=teacher_auth,
    )
    assert res.status_code == 200
    assert res.json()["paper"]["title"] == "Midterm Exam Revised"


# ── Enrollments ───────────────────────────────────────────────────────────────

def test_enrollment_flow(client: TestClient, teacher_auth: dict[str, str], student_auth: dict[str, str]):
    # Teacher creates subject
    res = client.post("/api/v1/subjects", json={"name": "Probability", "color": "#f59e0b"}, headers=teacher_auth)
    sub_data = res.json()["subject"]
    join_code = sub_data["joinCode"]
    sub_id = sub_data["id"]

    # Student joins with join code
    res = client.post("/api/v1/enrollments", json={"joinCode": join_code}, headers=student_auth)
    assert res.status_code == 201
    enr_data = res.json()["enrollment"]
    assert enr_data["status"] == "pending"
    enr_id = enr_data["id"]

    # Duplicate join request raises 409
    res = client.post("/api/v1/enrollments", json={"joinCode": join_code}, headers=student_auth)
    assert res.status_code == 409

    # Teacher lists enrollment requests
    res = client.get("/api/v1/enrollments", headers=teacher_auth)
    assert res.status_code == 200
    requests = res.json()["enrollments"]
    matching = [r for r in requests if r["id"] == enr_id]
    assert len(matching) == 1
    assert matching[0]["student"] == "Ada Lovelace"
    assert matching[0]["status"] == "pending"

    # Teacher approves enrollment
    res = client.patch(f"/api/v1/enrollments/{enr_id}", json={"status": "approved"}, headers=teacher_auth)
    assert res.status_code == 200
    assert res.json()["enrollment"]["status"] == "approved"

    # Student checks enrollments list
    res = client.get("/api/v1/enrollments", headers=student_auth)
    assert res.status_code == 200
    st_enrollments = res.json()["enrollments"]
    approved_sub = [e for e in st_enrollments if e["subjectId"] == sub_id]
    assert len(approved_sub) == 1
    assert approved_sub[0]["status"] == "approved"
    assert approved_sub[0]["teacherName"] == "Prof Euler"


# ── Submissions & Manual Review ────────────────────────────────────────────────

def upload_fixture(client, auth, filename, kind="answer"):
    response = client.post(
        "/api/v1/upload",
        files={"file": (filename, b"%PDF-1.4 test upload", "application/pdf")},
        data={"type": kind},
        headers=auth,
    )
    assert response.status_code == 201
    return response.json()["filePath"]


def approve_fixture_enrollment(client, teacher_auth, student_auth, join_code):
    response = client.post("/api/v1/enrollments", json={"joinCode": join_code}, headers=student_auth)
    assert response.status_code == 201
    enrollment_id = response.json()["enrollment"]["id"]
    response = client.patch(
        f"/api/v1/enrollments/{enrollment_id}", json={"status": "approved"}, headers=teacher_auth
    )
    assert response.status_code == 200


def test_submission_and_grading_flow(
    client: TestClient, teacher_auth: dict[str, str], student_auth: dict[str, str]
):
    # Setup: subject + approved enrollment + paper
    res = client.post("/api/v1/subjects", json={"name": "Physics", "color": "#06b6d4"}, headers=teacher_auth)
    sub_data = res.json()["subject"]
    join_code = sub_data["joinCode"]
    sub_id = sub_data["id"]

    res = client.post("/api/v1/enrollments", json={"joinCode": join_code}, headers=student_auth)
    enr_id = res.json()["enrollment"]["id"]
    client.patch(f"/api/v1/enrollments/{enr_id}", json={"status": "approved"}, headers=teacher_auth)

    dl = (datetime.now(timezone.utc) + timedelta(days=5)).isoformat()
    res = client.post("/api/v1/papers", json={"subjectId": sub_id, "title": "Mechanics Quiz", "deadline": dl}, headers=teacher_auth)
    paper_id = res.json()["paper"]["id"]

    # Student checks deadlines: should show Mechanics Quiz as submitted=False
    res = client.get("/api/v1/papers/deadlines", headers=student_auth)
    assert res.status_code == 200
    deadlines = res.json()["papers"]
    found = [d for d in deadlines if d["id"] == paper_id][0]
    assert found["submitted"] is False

    # Student submits answer sheet
    res = client.post(
        "/api/v1/submissions",
        json={"paperId": paper_id, "filePath": upload_fixture(client, student_auth, "ada_physics.pdf")},
        headers=student_auth,
    )
    assert res.status_code == 201
    sub_res = res.json()["submission"]
    assert sub_res["status"] == "submitted"
    assert sub_res["score"] is None
    assert sub_res["feedback"] is None
    assert sub_res["evaluationSource"] is None
    assert sub_res["qBreakdown"] == []
    assert client.get("/api/v1/results", headers=student_auth).json()["results"] == []
    submission_id = sub_res["id"]

    # Student deadline list now shows submitted=True with score
    res = client.get("/api/v1/papers/deadlines", headers=student_auth)
    deadlines = res.json()["papers"]
    found = [d for d in deadlines if d["id"] == paper_id][0]
    assert found["submitted"] is True
    assert found["score"] == sub_res["score"]

    # Duplicate submission raises 409
    res = client.post(
        "/api/v1/submissions",
        json={"paperId": paper_id, "filePath": "uploads/answer/ada_physics_2.pdf"},
        headers=student_auth,
    )
    assert res.status_code == 409

    # Teacher lists submissions for paper
    res = client.get(f"/api/v1/submissions?paperId={paper_id}", headers=teacher_auth)
    assert res.status_code == 200
    subs = res.json()["submissions"]
    assert len(subs) == 1
    assert subs[0]["student"] == "Ada Lovelace"
    assert subs[0]["score"] == sub_res["score"]

    # Teacher gets single submission detail
    res = client.get(f"/api/v1/submissions/{submission_id}", headers=teacher_auth)
    assert res.status_code == 200
    assert res.json()["submission"]["student"] == "Ada Lovelace"

    # Teacher overrides question marks
    override = [{"got": 6, "full": 8}, {"got": 3, "full": 4}]
    res = client.patch(
        f"/api/v1/submissions/{submission_id}/marks",
        json={"qBreakdown": override},
        headers=teacher_auth,
    )
    assert res.status_code == 200
    assert res.json()["submission"]["score"] == 75
    assert res.json()["submission"]["evaluationSource"] == "teacher_override"
    result = client.get("/api/v1/results", headers=student_auth).json()["results"][0]
    assert result["qBreakdown"] == override
    assert result["evaluationSource"] == "teacher_override"


def test_submission_deadline_passed_rejected(
    client: TestClient, teacher_auth: dict[str, str], student_auth: dict[str, str]
):
    res = client.post("/api/v1/subjects", json={"name": "History", "color": "#ef4444"}, headers=teacher_auth)
    sub_id = res.json()["subject"]["id"]

    # Paper with deadline in the past
    dl = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
    res = client.post("/api/v1/papers", json={"subjectId": sub_id, "title": "Old Essay", "deadline": dl}, headers=teacher_auth)
    paper_id = res.json()["paper"]["id"]

    res = client.post(
        "/api/v1/submissions",
        json={"paperId": paper_id, "filePath": "uploads/answer/late.pdf"},
        headers=student_auth,
    )
    assert res.status_code == 400
    assert "deadline has passed" in res.json()["detail"]


# ── Reevaluations ─────────────────────────────────────────────────────────────

def test_reevaluation_flow(
    client: TestClient, teacher_auth: dict[str, str], student_auth: dict[str, str]
):
    # Setup: subject + paper + submission
    res = client.post("/api/v1/subjects", json={"name": "Geometry", "color": "#ec4899"}, headers=teacher_auth)
    subject = res.json()["subject"]
    sub_id = subject["id"]
    approve_fixture_enrollment(client, teacher_auth, student_auth, subject["joinCode"])
    dl = (datetime.now(timezone.utc) + timedelta(days=5)).isoformat()
    res = client.post("/api/v1/papers", json={"subjectId": sub_id, "title": "Trig Exam", "deadline": dl}, headers=teacher_auth)
    paper_id = res.json()["paper"]["id"]

    res = client.post(
        "/api/v1/submissions",
        json={"paperId": paper_id, "filePath": upload_fixture(client, student_auth, "geom.pdf")},
        headers=student_auth,
    )
    submission_id = res.json()["submission"]["id"]

    # Student requests re-evaluation for question Q3
    res = client.post(
        "/api/v1/reevaluations",
        json={"submissionId": submission_id, "question": "Q3", "reason": "My proof uses Euler's formula which is valid."},
        headers=student_auth,
    )
    assert res.status_code == 201
    reeval = res.json()["reevaluation"]
    assert reeval["question"] == "Q3"
    assert reeval["status"] == "pending"
    reeval_id = reeval["id"]

    # Duplicate request for same question raises 409
    res = client.post(
        "/api/v1/reevaluations",
        json={"submissionId": submission_id, "question": "Q3", "reason": "Duplicate attempt."},
        headers=student_auth,
    )
    assert res.status_code == 409

    # Teacher lists reevaluations
    res = client.get("/api/v1/reevaluations", headers=teacher_auth)
    assert res.status_code == 200
    reevals = res.json()["reevaluations"]
    matching = [r for r in reevals if r["id"] == reeval_id]
    assert len(matching) == 1
    assert matching[0]["student"] == "Ada Lovelace"
    assert matching[0]["question"] == "Q3"

    # Teacher resolves reevaluation
    res = client.patch(
        f"/api/v1/reevaluations/{reeval_id}",
        json={"status": "approved", "teacherNote": "Proof verified and accepted."},
        headers=teacher_auth,
    )
    assert res.status_code == 200
    assert res.json()["reevaluation"]["status"] == "approved"
    assert res.json()["reevaluation"]["teacherNote"] == "Proof verified and accepted."


# ── Results, Stats & Analytics ────────────────────────────────────────────────

def test_results_and_analytics(
    client: TestClient, teacher_auth: dict[str, str], student_auth: dict[str, str]
):
    # Create subject + paper + submission
    res = client.post("/api/v1/subjects", json={"name": "Statistics", "color": "#8b5cf6"}, headers=teacher_auth)
    subject = res.json()["subject"]
    sub_id = subject["id"]
    approve_fixture_enrollment(client, teacher_auth, student_auth, subject["joinCode"])
    dl = (datetime.now(timezone.utc) + timedelta(days=5)).isoformat()
    res = client.post("/api/v1/papers", json={"subjectId": sub_id, "title": "Hypothesis Testing", "deadline": dl}, headers=teacher_auth)
    paper_id = res.json()["paper"]["id"]

    submitted = client.post(
        "/api/v1/submissions",
        json={"paperId": paper_id, "filePath": upload_fixture(client, student_auth, "stats.pdf")},
        headers=student_auth,
    )
    submission_id = submitted.json()["submission"]["id"]
    marks = client.patch(
        f"/api/v1/submissions/{submission_id}/marks",
        json={"qBreakdown": [{"got": 8, "full": 10}]},
        headers=teacher_auth,
    )
    assert marks.status_code == 200

    # Student results
    res = client.get("/api/v1/results", headers=student_auth)
    assert res.status_code == 200
    results = res.json()["results"]
    assert len(results) >= 1
    stat_item = [r for r in results if r["paper"] == "Hypothesis Testing"][0]
    assert stat_item["subject"] == "Statistics"
    assert stat_item["subjectColor"] == "#8b5cf6"

    # Student stats
    res = client.get("/api/v1/results/stats", headers=student_auth)
    assert res.status_code == 200
    stats = res.json()
    assert stats["totalSubmissions"] >= 1
    assert stats["avgScore"] > 0
    assert len(stats["scoreTrend"]) >= 1
    assert len(stats["bySubject"]) >= 1

    # Teacher analytics for paper
    res = client.get(f"/api/v1/analytics?paperId={paper_id}", headers=teacher_auth)
    assert res.status_code == 200
    analytics = res.json()
    assert analytics["totalSubmissions"] == 1
    assert len(analytics["students"]) == 1
    assert analytics["students"][0]["name"] == "Ada Lovelace"
    assert analytics["students"][0]["rank"] == 1

    # CSV Export
    res = client.get(f"/api/v1/export/csv?paperId={paper_id}", headers=teacher_auth)
    assert res.status_code == 200
    assert "text/csv" in res.headers["content-type"]
    assert "Ada Lovelace" in res.text
    assert "Hypothesis Testing" in res.text


# ── Cascading Deletion ────────────────────────────────────────────────────────

def test_cascading_deletion(
    client: TestClient, teacher_auth: dict[str, str], student_auth: dict[str, str]
):
    # Create subject, paper, enrollment, submission
    res = client.post("/api/v1/subjects", json={"name": "Discrete Math", "color": "#14b8a6"}, headers=teacher_auth)
    sub_data = res.json()["subject"]
    sub_id = sub_data["id"]
    join_code = sub_data["joinCode"]

    approve_fixture_enrollment(client, teacher_auth, student_auth, join_code)

    dl = (datetime.now(timezone.utc) + timedelta(days=5)).isoformat()
    res = client.post("/api/v1/papers", json={"subjectId": sub_id, "title": "Graph Theory", "deadline": dl}, headers=teacher_auth)
    paper_id = res.json()["paper"]["id"]

    res = client.post(
        "/api/v1/submissions",
        json={"paperId": paper_id, "filePath": upload_fixture(client, student_auth, "graph.pdf")},
        headers=student_auth,
    )
    submission_id = res.json()["submission"]["id"]

    # Delete subject -> cascades to papers, submissions, enrollments
    res = client.delete(f"/api/v1/subjects/{sub_id}", headers=teacher_auth)
    assert res.status_code == 200
    del_res = res.json()
    assert del_res["ok"] is True
    assert del_res["deletedPapers"] == 1
    assert del_res["deletedSubmissions"] == 1
    assert del_res["deletedEnrollments"] == 1

    # Verify paper is gone
    res = client.get(f"/api/v1/papers?subjectId={sub_id}", headers=teacher_auth)
    assert res.status_code == 404

    # Verify submission is gone
    res = client.get(f"/api/v1/submissions/{submission_id}", headers=teacher_auth)
    assert res.status_code == 404


# ── File Upload & Remediation Tests ───────────────────────────────────────────

def test_file_upload_api(client: TestClient, teacher_auth: dict[str, str], monkeypatch, tmp_path):
    monkeypatch.setenv("ACADEMIC_UPLOAD_DIR", str(tmp_path))
    file_bytes = b"%PDF-1.4 dummy pdf content for testing"
    files = {"file": ("sample_qp.pdf", io.BytesIO(file_bytes), "application/pdf")}
    data = {"type": "qp"}

    res = client.post("/api/v1/upload", files=files, data=data, headers=teacher_auth)
    assert res.status_code == 201
    assert "uploads/qp/" in res.json()["filePath"]
    assert res.json()["filePath"].endswith(".pdf")

    # Spoofed PDF (invalid magic bytes) must be rejected by unified Phase 3 validation
    bad_files = {"file": ("fake.pdf", io.BytesIO(b"not a real pdf"), "application/pdf")}
    res_bad = client.post("/api/v1/upload", files=bad_files, data=data, headers=teacher_auth)
    assert res_bad.status_code == 400
    assert "PDF signature" in res_bad.json()["detail"]


def test_optional_deadline_and_contract_fields(
    client: TestClient,
    teacher_auth: dict[str, str],
    student_auth: dict[str, str],
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv("ACADEMIC_UPLOAD_DIR", str(tmp_path))
    # Create subject & enroll student
    sub = client.post("/api/v1/subjects", json={"name": "Topology", "color": "#0ea5e9"}, headers=teacher_auth).json()["subject"]
    enr_res = client.post("/api/v1/enrollments", json={"joinCode": sub["joinCode"]}, headers=student_auth)
    assert enr_res.status_code == 201
    enr_payload = enr_res.json()
    assert enr_payload["enrollment"]["subjectId"] == sub["id"]
    assert enr_payload["enrollment"]["subjectColor"] == "#0ea5e9"
    assert enr_payload["enrollment"]["teacherName"] == "Prof Euler"
    client.patch(f"/api/v1/enrollments/{enr_payload['enrollment']['id']}", json={"status": "approved"}, headers=teacher_auth)

    # Teacher enrollment list includes subjectColor
    t_enr = client.get("/api/v1/enrollments", headers=teacher_auth).json()["enrollments"]
    assert t_enr[0]["subjectColor"] == "#0ea5e9"

    # Upload QP & create paper with null deadline
    qp_res = client.post(
        "/api/v1/upload",
        files={"file": ("topo_qp.pdf", io.BytesIO(b"%PDF-1.4 qp"), "application/pdf")},
        data={"type": "qp"},
        headers=teacher_auth,
    )
    qp_path = qp_res.json()["filePath"]
    p_res = client.post(
        "/api/v1/papers",
        json={"subjectId": sub["id"], "title": "Open Quiz", "deadline": None, "qpPath": qp_path},
        headers=teacher_auth,
    )
    assert p_res.status_code == 201
    paper = p_res.json()["paper"]
    assert paper["deadline"] is None
    assert paper["qpPath"] == qp_path
    assert len(paper["date"]) == 10

    # Student can submit when deadline is None
    sub_res = client.post(
        "/api/v1/submissions",
        json={"paperId": paper["id"], "filePath": upload_fixture(client, student_auth, "topo_ans.pdf")},
        headers=student_auth,
    )
    assert sub_res.status_code == 201
    submission_id = sub_res.json()["submission"]["id"]

    # Deadlines response includes subjectId, submissionId, submissionStatus, feedback, qBreakdown
    dl_items = client.get("/api/v1/papers/deadlines", headers=student_auth).json()["papers"]
    dl_item = [d for d in dl_items if d["id"] == paper["id"]][0]
    assert dl_item["subjectId"] == sub["id"]
    assert dl_item["submissionId"] == submission_id
    assert dl_item["submissionStatus"] == "submitted"
    assert dl_item["qBreakdown"] == []

    # Teacher sets then clears deadline and persists solutionPath
    future_dl = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
    client.patch(f"/api/v1/papers/{paper['id']}", json={"deadline": future_dl}, headers=teacher_auth)
    solution_path = upload_fixture(client, teacher_auth, "sol.pdf", "solution")
    cleared = client.patch(
        f"/api/v1/papers/{paper['id']}",
        json={"deadline": None, "solutionPath": solution_path},
        headers=teacher_auth,
    )
    assert cleared.status_code == 200
    assert cleared.json()["paper"]["deadline"] is None
    assert cleared.json()["paper"]["solutionPath"] == solution_path


def test_cross_user_authorization_and_download_access(
    client: TestClient,
    teacher_auth: dict[str, str],
    other_teacher_auth: dict[str, str],
    student_auth: dict[str, str],
    other_student_auth: dict[str, str],
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv("ACADEMIC_UPLOAD_DIR", str(tmp_path))
    sub = client.post("/api/v1/subjects", json={"name": "Number Theory", "color": "#7c3aed"}, headers=teacher_auth).json()["subject"]
    enr = client.post("/api/v1/enrollments", json={"joinCode": sub["joinCode"]}, headers=student_auth).json()["enrollment"]
    client.patch(f"/api/v1/enrollments/{enr['id']}", json={"status": "approved"}, headers=teacher_auth)

    qp_path = client.post(
        "/api/v1/upload",
        files={"file": ("nt_qp.pdf", io.BytesIO(b"%PDF-1.4 nt qp"), "application/pdf")},
        data={"type": "qp"},
        headers=teacher_auth,
    ).json()["filePath"]
    sol_path = client.post(
        "/api/v1/upload",
        files={"file": ("nt_sol.pdf", io.BytesIO(b"%PDF-1.4 nt sol"), "application/pdf")},
        data={"type": "solution"},
        headers=teacher_auth,
    ).json()["filePath"]

    dl = (datetime.now(timezone.utc) + timedelta(days=4)).isoformat()
    paper = client.post(
        "/api/v1/papers",
        json={"subjectId": sub["id"], "title": "Primes Test", "deadline": dl, "qpPath": qp_path, "solutionPath": sol_path},
        headers=teacher_auth,
    ).json()["paper"]

    ans_path = client.post(
        "/api/v1/upload",
        files={"file": ("ada_nt.pdf", io.BytesIO(b"%PDF-1.4 ada ans"), "application/pdf")},
        data={"type": "answer"},
        headers=student_auth,
    ).json()["filePath"]
    submission_id = client.post(
        "/api/v1/submissions",
        json={"paperId": paper["id"], "filePath": ans_path},
        headers=student_auth,
    ).json()["submission"]["id"]
    reeval_id = client.post(
        "/api/v1/reevaluations",
        json={"submissionId": submission_id, "question": "Q2", "reason": "Check proof"},
        headers=student_auth,
    ).json()["reevaluation"]["id"]

    other_subject = client.post(
        "/api/v1/subjects", json={"name": "Own subject", "color": "#7c3aed"}, headers=other_teacher_auth
    ).json()["subject"]
    assert client.post(
        "/api/v1/papers",
        json={"subjectId": other_subject["id"], "title": "Invalid attachment", "qpPath": qp_path},
        headers=other_teacher_auth,
    ).status_code == 400
    assert client.post(
        "/api/v1/submissions",
        json={"paperId": paper["id"], "filePath": ans_path},
        headers=other_student_auth,
    ).status_code == 403

    # Teacher B cannot read/update/delete Teacher A's subject, paper, submission, enrollment, reevaluation, analytics, CSV
    assert client.patch(f"/api/v1/subjects/{sub['id']}", json={"name": "Hijack"}, headers=other_teacher_auth).status_code == 404
    assert client.delete(f"/api/v1/subjects/{sub['id']}", headers=other_teacher_auth).status_code == 404
    assert client.get(f"/api/v1/papers?subjectId={sub['id']}", headers=other_teacher_auth).status_code == 404
    assert client.patch(f"/api/v1/papers/{paper['id']}", json={"title": "Hijack"}, headers=other_teacher_auth).status_code == 404
    assert client.delete(f"/api/v1/papers/{paper['id']}", headers=other_teacher_auth).status_code == 404
    assert client.get(f"/api/v1/submissions?paperId={paper['id']}", headers=other_teacher_auth).status_code == 404
    assert client.get(f"/api/v1/submissions/{submission_id}", headers=other_teacher_auth).status_code == 403
    assert client.patch(f"/api/v1/submissions/{submission_id}/marks", json={"qBreakdown": [{"got": 1, "full": 10}]}, headers=other_teacher_auth).status_code == 403
    assert client.patch(f"/api/v1/enrollments/{enr['id']}", json={"status": "rejected"}, headers=other_teacher_auth).status_code == 403
    assert client.patch(f"/api/v1/reevaluations/{reeval_id}", json={"status": "rejected"}, headers=other_teacher_auth).status_code == 403
    assert client.get(f"/api/v1/analytics?paperId={paper['id']}", headers=other_teacher_auth).status_code == 404
    assert client.get(f"/api/v1/export/csv?paperId={paper['id']}", headers=other_teacher_auth).status_code == 404

    # Student B cannot view Student A's submission or request reevaluation on it
    assert client.get(f"/api/v1/submissions/{submission_id}", headers=other_student_auth).status_code == 403
    assert client.post(
        "/api/v1/reevaluations",
        json={"submissionId": submission_id, "question": "Q1", "reason": "Not mine"},
        headers=other_student_auth,
    ).status_code == 404

    # Role checks: teacher rejected from student results; student rejected from teacher endpoints
    assert client.get("/api/v1/results", headers=teacher_auth).status_code == 403
    assert client.get("/api/v1/subjects", headers=student_auth).status_code == 403
    assert client.get(f"/api/v1/analytics?paperId={paper['id']}", headers=student_auth).status_code == 403

    # File download authorization
    assert client.get(f"/api/v1/upload/file?path={qp_path}", headers=student_auth).status_code == 200
    assert client.get(f"/api/v1/upload/file?path={qp_path}", headers=other_student_auth).status_code == 403
    assert client.get(f"/api/v1/upload/file?path={sol_path}", headers=student_auth).status_code == 403
    assert client.get(f"/api/v1/upload/file?path={sol_path}", headers=teacher_auth).status_code == 200
    assert client.get(f"/api/v1/upload/file?path={ans_path}", headers=student_auth).status_code == 200
    assert client.get(f"/api/v1/upload/file?path={ans_path}", headers=other_student_auth).status_code == 403
    assert client.get(f"/api/v1/upload/file?path={ans_path}", headers=other_teacher_auth).status_code == 403


def test_paper_and_subject_deletion_cleans_reevals_and_files(
    client: TestClient,
    teacher_auth: dict[str, str],
    other_teacher_auth: dict[str, str],
    student_auth: dict[str, str],
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv("ACADEMIC_UPLOAD_DIR", str(tmp_path))

    # Other teacher's unaffected subject & paper
    other_sub = client.post("/api/v1/subjects", json={"name": "Other Sub", "color": "#10b981"}, headers=other_teacher_auth).json()["subject"]
    other_paper = client.post(
        "/api/v1/papers",
        json={"subjectId": other_sub["id"], "title": "Other Paper", "deadline": None},
        headers=other_teacher_auth,
    ).json()["paper"]

    # Teacher A creates subject + 2 papers + submissions + reevaluations + files
    sub = client.post("/api/v1/subjects", json={"name": "Combinatorics", "color": "#f59e0b"}, headers=teacher_auth).json()["subject"]
    approve_fixture_enrollment(client, teacher_auth, student_auth, sub["joinCode"])
    qp1 = client.post(
        "/api/v1/upload",
        files={"file": ("p1.pdf", io.BytesIO(b"%PDF-1.4 p1"), "application/pdf")},
        data={"type": "qp"},
        headers=teacher_auth,
    ).json()["filePath"]
    p1 = client.post(
        "/api/v1/papers",
        json={"subjectId": sub["id"], "title": "Paper One", "deadline": None, "qpPath": qp1},
        headers=teacher_auth,
    ).json()["paper"]
    p2 = client.post(
        "/api/v1/papers",
        json={"subjectId": sub["id"], "title": "Paper Two", "deadline": None},
        headers=teacher_auth,
    ).json()["paper"]

    ans1 = client.post(
        "/api/v1/upload",
        files={"file": ("ans1.pdf", io.BytesIO(b"%PDF-1.4 a1"), "application/pdf")},
        data={"type": "answer"},
        headers=student_auth,
    ).json()["filePath"]
    s1_id = client.post(
        "/api/v1/submissions",
        json={"paperId": p1["id"], "filePath": ans1},
        headers=student_auth,
    ).json()["submission"]["id"]
    s2_id = client.post(
        "/api/v1/submissions",
        json={"paperId": p2["id"], "filePath": upload_fixture(client, student_auth, "a2.pdf")},
        headers=student_auth,
    ).json()["submission"]["id"]

    client.post("/api/v1/reevaluations", json={"submissionId": s1_id, "question": "Q1", "reason": "Reeval 1"}, headers=student_auth)
    client.post("/api/v1/reevaluations", json={"submissionId": s2_id, "question": "Q4", "reason": "Reeval 2"}, headers=student_auth)

    # Delete Paper 1 -> removes s1, Q1 reeval, and qp1/ans1 files; Paper 2 & s2 remain
    del_p1 = client.delete(f"/api/v1/papers/{p1['id']}", headers=teacher_auth)
    assert del_p1.status_code == 200
    assert del_p1.json()["deletedSubmissions"] == 1
    assert client.get(f"/api/v1/submissions/{s1_id}", headers=teacher_auth).status_code == 404
    assert not (tmp_path / "qp" / qp1.split("/")[-1]).exists()
    assert not (tmp_path / "answer" / ans1.split("/")[-1]).exists()
    assert client.get(f"/api/v1/submissions/{s2_id}", headers=teacher_auth).status_code == 200
    reevals = client.get("/api/v1/reevaluations", headers=teacher_auth).json()["reevaluations"]
    assert len(reevals) == 1
    assert reevals[0]["question"] == "Q4"

    # Delete Subject -> cascades to Paper 2, s2, Q4 reeval
    del_sub = client.delete(f"/api/v1/subjects/{sub['id']}", headers=teacher_auth)
    assert del_sub.status_code == 200
    assert client.get(f"/api/v1/submissions/{s2_id}", headers=teacher_auth).status_code == 404
    assert client.get("/api/v1/reevaluations", headers=teacher_auth).json()["reevaluations"] == []

    # Other teacher's data completely intact
    assert len(client.get(f"/api/v1/papers?subjectId={other_sub['id']}", headers=other_teacher_auth).json()["papers"]) == 1
    assert other_paper["id"]


# ── Missing Authorization Coverage: Unauthenticated & List Isolation ──────────

@pytest.mark.parametrize(
    "method,path,kwargs",
    [
        ("GET", "/api/v1/subjects", {}),
        ("POST", "/api/v1/subjects", {"json": {"name": "Unauth Sub", "color": "#7c3aed"}}),
        ("PATCH", "/api/v1/subjects/000000000000000000000001", {"json": {"name": "Updated"}}),
        ("DELETE", "/api/v1/subjects/000000000000000000000001", {}),
        ("GET", "/api/v1/papers?subjectId=000000000000000000000001", {}),
        ("POST", "/api/v1/papers", {"json": {"subjectId": "000000000000000000000001", "title": "P", "deadline": None}}),
        ("GET", "/api/v1/papers/deadlines", {}),
        ("GET", "/api/v1/papers/lookup?code=ALG-MT-01", {}),
        ("PATCH", "/api/v1/papers/000000000000000000000001", {"json": {"title": "Updated"}}),
        ("DELETE", "/api/v1/papers/000000000000000000000001", {}),
        ("GET", "/api/v1/submissions?paperId=000000000000000000000001", {}),
        ("POST", "/api/v1/submissions", {"json": {"paperId": "000000000000000000000001", "filePath": "uploads/answer/a.pdf"}}),
        ("GET", "/api/v1/submissions/000000000000000000000001", {}),
        ("PATCH", "/api/v1/submissions/000000000000000000000001/marks", {"json": {"qBreakdown": [{"got": 8, "full": 10}]}}),
        ("GET", "/api/v1/enrollments", {}),
        ("POST", "/api/v1/enrollments", {"json": {"joinCode": "ALG-7X3K"}}),
        ("PATCH", "/api/v1/enrollments/000000000000000000000001", {"json": {"status": "approved"}}),
        ("GET", "/api/v1/reevaluations", {}),
        ("POST", "/api/v1/reevaluations", {"json": {"submissionId": "000000000000000000000001", "question": "Q1", "reason": "Check"}}),
        ("PATCH", "/api/v1/reevaluations/000000000000000000000001", {"json": {"status": "approved"}}),
        ("GET", "/api/v1/results", {}),
        ("GET", "/api/v1/results/stats", {}),
        ("GET", "/api/v1/analytics?paperId=000000000000000000000001", {}),
        ("GET", "/api/v1/export/csv?paperId=000000000000000000000001", {}),
        ("POST", "/api/v1/upload", {"files": {"file": ("test.pdf", b"%PDF-1.4 test", "application/pdf")}, "data": {"type": "qp"}}),
        ("GET", "/api/v1/upload/file?path=uploads/qp/test.pdf", {}),
    ],
)
def test_migrated_endpoints_require_authentication(
    client: TestClient, method: str, path: str, kwargs: dict
):
    res = client.request(method, path, **kwargs)
    assert res.status_code == 401


def test_teacher_list_endpoints_isolate_records_across_teachers(
    client: TestClient,
    teacher_auth: dict[str, str],
    other_teacher_auth: dict[str, str],
    student_auth: dict[str, str],
):
    # Teacher A creates subject, enrollment, paper, submission, reevaluation
    sub_a = client.post("/api/v1/subjects", json={"name": "Teacher A Algebra", "color": "#7c3aed"}, headers=teacher_auth).json()["subject"]
    enr_a = client.post("/api/v1/enrollments", json={"joinCode": sub_a["joinCode"]}, headers=student_auth).json()["enrollment"]
    assert client.patch(f"/api/v1/enrollments/{enr_a['id']}", json={"status": "approved"}, headers=teacher_auth).status_code == 200
    paper_a = client.post(
        "/api/v1/papers",
        json={"subjectId": sub_a["id"], "title": "Teacher A Quiz", "deadline": None},
        headers=teacher_auth,
    ).json()["paper"]
    subm_a = client.post(
        "/api/v1/submissions",
        json={"paperId": paper_a["id"], "filePath": upload_fixture(client, student_auth, "ta_sub.pdf")},
        headers=student_auth,
    ).json()["submission"]
    reeval_a = client.post(
        "/api/v1/reevaluations",
        json={"submissionId": subm_a["id"], "question": "Q1", "reason": "Teacher A review"},
        headers=student_auth,
    ).json()["reevaluation"]

    # Teacher B creates own subject so Teacher B's list endpoints are exercised non-trivially
    sub_b = client.post("/api/v1/subjects", json={"name": "Teacher B Geometry", "color": "#10b981"}, headers=other_teacher_auth).json()["subject"]

    # GET /api/v1/subjects as Teacher B omits Teacher A's subject
    subs_b_res = client.get("/api/v1/subjects", headers=other_teacher_auth)
    assert subs_b_res.status_code == 200
    sub_b_ids = [s["id"] for s in subs_b_res.json()["subjects"]]
    assert sub_b["id"] in sub_b_ids
    assert sub_a["id"] not in sub_b_ids

    # GET /api/v1/enrollments as Teacher B omits Teacher A's enrollment
    enrs_b_res = client.get("/api/v1/enrollments", headers=other_teacher_auth)
    assert enrs_b_res.status_code == 200
    enr_b_ids = [e["id"] for e in enrs_b_res.json()["enrollments"]]
    assert enr_a["id"] not in enr_b_ids

    # GET /api/v1/reevaluations as Teacher B omits Teacher A's reevaluation
    reevals_b_res = client.get("/api/v1/reevaluations", headers=other_teacher_auth)
    assert reevals_b_res.status_code == 200
    reeval_b_ids = [r["id"] for r in reevals_b_res.json()["reevaluations"]]
    assert reeval_a["id"] not in reeval_b_ids



