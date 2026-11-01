import json
import logging
from datetime import datetime, timezone
from typing import List, Dict, Any, Tuple
from backend.app.schemas.schemas import SummaryDraftSchema

logger = logging.getLogger(__name__)


class SummaryService:
    GENERATOR_VERSION = "summary-extractor-v1.0"

    # Unsupported diagnostic / clinical terms that should be rejected if hallucinated
    FORBIDDEN_CLINICAL_TERMS = {
        "diagnosed with",
        "bipolar disorder",
        "schizophrenia",
        "major depressive disorder",
        "borderline personality",
        "prescription required",
        "prescribed",
        "clinical prognosis",
    }

    @classmethod
    def generate_extractive_summary(
        cls, messages: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Generates a reliable, evidence-linked extractive summary from bounded participant messages.
        Every single claim is tied directly to its origin message ID.
        """
        now_iso = datetime.now(timezone.utc).isoformat()
        valid_message_ids = [m["id"] for m in messages if m.get("speaker") == "participant"]

        summary_points = []
        timeline = []
        themes = set()
        uncertainties = []

        for msg in messages:
            if msg.get("speaker") != "participant":
                continue
            text = msg.get("text", "").strip()
            msg_id = msg.get("id")
            timestamp_str = msg.get("created_at")
            if isinstance(timestamp_str, datetime):
                timestamp_str = timestamp_str.isoformat()

            # Split into simple sentences
            sentences = [s.strip() for s in text.replace("\n", ". ").split(". ") if len(s.strip()) > 5]
            for s in sentences:
                clean_s = s.rstrip(".")
                summary_points.append({
                    "point": f"Participant reported: \"{clean_s}\"",
                    "source_message_ids": [msg_id],
                })

                lower_s = clean_s.lower()
                if any(w in lower_s for w in ["anxious", "panic", "worry", "fear"]):
                    themes.add("Anxiety & Worry")
                if any(w in lower_s for w in ["hopeless", "sad", "down", "depress", "exhausted"]):
                    themes.add("Low Mood & Exhaustion")
                if any(w in lower_s for w in ["overwhelm", "pressure", "stress", "work"]):
                    themes.add("Stress & Overwhelm")
                if any(w in lower_s for w in ["alone", "isolate", "nobody"]):
                    themes.add("Isolation")
                if any(w in lower_s for w in ["medication", "dose", "pill", "prescri", "doctor", "drug"]):
                    themes.add("Medication / Treatment Inquiry")

                timeline.append({
                    "timestamp": timestamp_str or now_iso,
                    "event": f"Shared message regarding self-experience (\"{clean_s[:60]}...\")",
                    "source_message_ids": [msg_id],
                })

        if not summary_points:
            summary_points.append({
                "point": "Participant engaged in session without recording specific text details.",
                "source_message_ids": valid_message_ids[:1] if valid_message_ids else [],
            })

        if not themes:
            themes.add("General Check-in")

        uncertainties.append(
            "Self-reported statements reflect individual perspective; not independently clinically verified."
        )

        draft = {
            "summary_points": summary_points,
            "participant_reported_themes": sorted(list(themes)),
            "timeline": timeline,
            "uncertainties": uncertainties,
            "source_message_ids": valid_message_ids,
            "generated_at": now_iso,
            "generator_version": cls.GENERATOR_VERSION,
            "is_fallback": True,
        }

        return draft

    @classmethod
    def validate_summary_schema(
        cls, draft_data: Dict[str, Any], allowed_message_ids: List[str]
    ) -> Tuple[bool, str]:
        """
        Strict validation of summary payload:
        1. Validates schema using Pydantic SummaryDraftSchema.
        2. Ensures 100% of claims cite message IDs that exist in allowed_message_ids.
        3. Rejects hallucinated clinical diagnosis terms.
        """
        try:
            schema_inst = SummaryDraftSchema(**draft_data)
        except Exception as e:
            return False, f"Schema validation error: {e}"

        allowed_set = set(allowed_message_ids)

        # Validate points
        for item in schema_inst.summary_points:
            if not item.source_message_ids:
                return False, f"Summary point '{item.point}' has no source message IDs."
            for m_id in item.source_message_ids:
                if m_id not in allowed_set:
                    return False, f"Invalid source message ID '{m_id}' not found in case window."
            lower_text = item.point.lower()
            for forbidden in cls.FORBIDDEN_CLINICAL_TERMS:
                if forbidden in lower_text:
                    return False, f"Summary contains unverified clinical term: '{forbidden}'."

        # Validate timeline
        for item in schema_inst.timeline:
            for m_id in item.source_message_ids:
                if m_id not in allowed_set:
                    return False, f"Timeline entry references invalid source message ID '{m_id}'."

        return True, ""


summary_service = SummaryService()
