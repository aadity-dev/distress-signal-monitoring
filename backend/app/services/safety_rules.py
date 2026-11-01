import logging
from typing import Dict, Any
from backend.app.rules.rule_engine import rule_engine

logger = logging.getLogger(__name__)


class SafetyRuleService:
    @staticmethod
    def run_rules(text: str, message_id: str) -> Dict[str, Any]:
        """
        Runs deterministic safety rules on message text.
        Guarantees that exceptions do not crash the pipeline and returns FAILED status.
        """
        try:
            return rule_engine.evaluate(text=text, message_id=message_id)
        except Exception as exc:
            logger.error("Safety rule engine exception on message %s: %s", message_id, exc)
            return {
                "analysis_id": "error",
                "message_id": message_id,
                "rule_set_version": rule_engine.VERSION,
                "signals": [],
                "analysis_status": "FAILED",
                "error": "Safety analysis error",
            }


safety_rule_service = SafetyRuleService()
