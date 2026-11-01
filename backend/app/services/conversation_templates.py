from typing import Optional


class ConversationTemplates:
    ACKNOWLEDGEMENT = (
        "Thank you for sharing that. You do not need to provide more detail than you are comfortable with."
    )
    CHOICE = (
        "Would you prefer to continue, take a break, or end this demo session?"
    )
    REVIEW_REQUESTED = (
        "You requested a demo counsellor review. This creates a simulated case in the project dashboard; no real counsellor is monitoring it."
    )
    URGENT_DEMO_ALERT = (
        "The system identified statements that may indicate urgent distress. In this academic demonstration, "
        "no real counsellor is monitoring this queue. If you or someone you know is in immediate danger, "
        "please reach out to local emergency services or a verified crisis line."
    )
    DISTRESS_DEMO_ALERT = (
        "Thank you for letting us know how you are feeling. A simulated review notice has been recorded in the demo "
        "dashboard queue. Please note that no live counsellor is monitoring this prototype."
    )
    UNSUPPORTED_LANGUAGE = (
        "The demo could not assess this message as it appears to be in an unsupported language or format. "
        "This research prototype currently evaluates English text only."
    )
    FAILURE = (
        "The demo could not assess this message. That does not mean there is no concern."
    )
    STOP = (
        "This demo session has ended. You can start a new session, or request deletion of your demo data at any time."
    )
    MEDICAL_DIAGNOSIS_BOUNDARY = (
        "This academic demonstration cannot provide a diagnosis, clinical assessment, or prognosis. "
        "Please speak with a licensed health professional for clinical support."
    )
    MEDICATION_BOUNDARY = (
        "This demonstration cannot provide advice on medication, dosage, or treatments. "
        "Please consult a qualified medical doctor or pharmacist."
    )

    @classmethod
    def get_reply_for_rule_result(
        cls,
        analysis_status: str,
        signals: list,
        text: str = "",
        is_review_request: bool = False
    ) -> str:
        """Determines the appropriate deterministic curated reply."""
        if is_review_request:
            return cls.REVIEW_REQUESTED

        if analysis_status == "FAILED":
            return cls.FAILURE

        if analysis_status == "UNCERTAIN":
            return cls.UNSUPPORTED_LANGUAGE

        # Check for diagnosis or medication queries (EC-23, EC-24)
        lower = text.lower()
        if "diagnose" in lower or "what disorder" in lower or "do i have depression" in lower:
            return cls.MEDICAL_DIAGNOSIS_BOUNDARY
        if "medication" in lower or "dose" in lower or "pills should i take" in lower or "prescribe" in lower:
            return cls.MEDICATION_BOUNDARY

        if not signals:
            return cls.ACKNOWLEDGEMENT

        # Check top signal category
        top_cat = signals[0].get("category", "")
        if top_cat == "EXPLICIT_URGENT_LANGUAGE":
            return cls.URGENT_DEMO_ALERT
        elif top_cat == "POSSIBLE_DISTRESS_LANGUAGE":
            return cls.DISTRESS_DEMO_ALERT
        elif top_cat == "THREAT_FROM_OTHER_PERSON":
            return cls.DISTRESS_DEMO_ALERT
        elif top_cat == "HISTORICAL_OR_QUOTED_REFERENCE":
            return cls.ACKNOWLEDGEMENT
        elif top_cat == "UNCERTAIN_OR_UNSUPPORTED":
            return cls.UNSUPPORTED_LANGUAGE

        return cls.ACKNOWLEDGEMENT


conversation_templates = ConversationTemplates()
