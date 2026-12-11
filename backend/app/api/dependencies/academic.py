"""
Academic dependencies — repository and service factories for Subjects, Papers,
Submissions, Enrollments, Reevaluations, and Analytics.
"""
from __future__ import annotations

from fastapi import Depends
from app.api.dependencies.auth import get_user_repo
from app.db.client import get_database
from app.repositories.subject_repository import SubjectRepository
from app.repositories.paper_repository import PaperRepository
from app.repositories.submission_repository import SubmissionRepository
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.reevaluation_repository import ReevaluationRepository
from app.repositories.user_repository import UserRepository
from app.services.subject_service import SubjectService
from app.services.paper_service import PaperService
from app.services.submission_service import SubmissionService
from app.services.enrollment_service import EnrollmentService
from app.services.reevaluation_service import ReevaluationService
from app.services.analytics_service import AnalyticsService


def get_subject_repo() -> SubjectRepository:
    return SubjectRepository(get_database())


def get_paper_repo() -> PaperRepository:
    return PaperRepository(get_database())


def get_submission_repo() -> SubmissionRepository:
    return SubmissionRepository(get_database())


def get_enrollment_repo() -> EnrollmentRepository:
    return EnrollmentRepository(get_database())


def get_reeval_repo() -> ReevaluationRepository:
    return ReevaluationRepository(get_database())


def get_subject_service(
    subject_repo: SubjectRepository = Depends(get_subject_repo),
    paper_repo: PaperRepository = Depends(get_paper_repo),
    sub_repo: SubmissionRepository = Depends(get_submission_repo),
    enr_repo: EnrollmentRepository = Depends(get_enrollment_repo),
    reeval_repo: ReevaluationRepository = Depends(get_reeval_repo),
) -> SubjectService:
    return SubjectService(subject_repo, paper_repo, sub_repo, enr_repo, reeval_repo)


def get_paper_service(
    paper_repo: PaperRepository = Depends(get_paper_repo),
    subject_repo: SubjectRepository = Depends(get_subject_repo),
    sub_repo: SubmissionRepository = Depends(get_submission_repo),
    enr_repo: EnrollmentRepository = Depends(get_enrollment_repo),
    reeval_repo: ReevaluationRepository = Depends(get_reeval_repo),
) -> PaperService:
    return PaperService(paper_repo, subject_repo, sub_repo, enr_repo, reeval_repo)


def get_submission_service(
    sub_repo: SubmissionRepository = Depends(get_submission_repo),
    paper_repo: PaperRepository = Depends(get_paper_repo),
    user_repo: UserRepository = Depends(get_user_repo),
    enr_repo: EnrollmentRepository = Depends(get_enrollment_repo),
) -> SubmissionService:
    return SubmissionService(sub_repo, paper_repo, user_repo, enr_repo)


def get_enrollment_service(
    enr_repo: EnrollmentRepository = Depends(get_enrollment_repo),
    subject_repo: SubjectRepository = Depends(get_subject_repo),
    user_repo: UserRepository = Depends(get_user_repo),
) -> EnrollmentService:
    return EnrollmentService(enr_repo, subject_repo, user_repo)


def get_reevaluation_service(
    reeval_repo: ReevaluationRepository = Depends(get_reeval_repo),
    sub_repo: SubmissionRepository = Depends(get_submission_repo),
    paper_repo: PaperRepository = Depends(get_paper_repo),
    subject_repo: SubjectRepository = Depends(get_subject_repo),
    user_repo: UserRepository = Depends(get_user_repo),
) -> ReevaluationService:
    return ReevaluationService(reeval_repo, sub_repo, paper_repo, subject_repo, user_repo)


def get_analytics_service(
    sub_repo: SubmissionRepository = Depends(get_submission_repo),
    paper_repo: PaperRepository = Depends(get_paper_repo),
    subject_repo: SubjectRepository = Depends(get_subject_repo),
    user_repo: UserRepository = Depends(get_user_repo),
) -> AnalyticsService:
    return AnalyticsService(sub_repo, paper_repo, subject_repo, user_repo)
