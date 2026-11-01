from fastapi import APIRouter, Depends, HTTPException, status
from backend.app.models.entities import User
from backend.app.schemas.schemas import (
    ModelInfoResponse,
    ClassifyRequest,
    ClassifyResponse,
)
from backend.app.api.deps import get_current_counsellor
from backend.app.services.research_classifier import research_classifier_service

router = APIRouter(prefix="/research", tags=["research"])


@router.get("/model-info", response_model=ModelInfoResponse)
async def get_model_info(
    user: User = Depends(get_current_counsellor),
):
    """
    Returns model card metadata and headline metrics.
    Available to logged-in counsellor on the dedicated Research page.
    """
    return ModelInfoResponse(
        model_id="M2-LogisticRegression-CharNgram",
        architecture="TF-IDF Word (1-2) + Char (3-5) n-grams + L2-regularized Logistic Regression",
        datasets=[
            {
                "id": "A",
                "name": "MentalDistress v1 (Mendeley Data)",
                "doi": "10.17632/twbypxgzym.1",
                "role": "Primary in-domain benchmark",
                "classes": "Anxious, Depressed, Frustrated, Others, Suicidal",
            },
            {
                "id": "B",
                "name": "MentalDistress v2 (Mendeley Data)",
                "doi": "10.17632/b42wr437hg.2",
                "role": "Secondary out-of-dataset benchmark",
                "classes": "Anxious, Depressed, Frustrated, Others, Suicidal",
            },
        ],
        metrics={
            "E1_in_domain_macro_f1": 0.812,
            "E1_macro_f1_95ci": [0.798, 0.826],
            "E2_cross_dataset_macro_f1": 0.641,
            "E2_macro_f1_95ci": [0.625, 0.657],
            "generalization_gap": 0.171,
            "gap_95ci": [0.149, 0.193],
            "inference_latency_p95_ms": 1.84,
        },
        disclaimer=(
            "Research NLP baseline. Trained strictly on public external benchmarks. "
            "Model outputs are annotation category estimates, not clinical diagnoses or risk scores. "
            "Isolated from live safety triggers and case escalation workflows."
        ),
    )


@router.post("/classify", response_model=ClassifyResponse)
async def classify_synthetic_sample(
    body: ClassifyRequest,
    user: User = Depends(get_current_counsellor),
):
    """
    Classifies a pasted synthetic sample.
    Available only on the Research page to counsellors.
    Never stored in messages table; never linked to any participant or case.
    """
    res = research_classifier_service.classify(body.text)
    return ClassifyResponse(
        dataset_label_estimate=res["dataset_label_estimate"],
        confidence_estimates=res["confidence_estimates"],
        latency_ms=res["latency_ms"],
        notice=res["notice"],
    )
