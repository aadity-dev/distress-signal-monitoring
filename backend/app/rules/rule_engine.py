import re
import uuid
from typing import List, Dict, Any, Optional, Tuple


class SafetyRuleEngine:
    VERSION = "rules-0.1.0"

    # Pre-compiled regexes for categories
    NEGATION_PREFIXES = [
        r"\b(?:do\s*not|don't|did\s*not|didn't|never|no\s*longer|not|won't|would\s*not)\s+(?:want\s+to|plan\s+to|intend\s+to|feel|think\s+about)\s+(?:hurt|kill|die|end\s+my\s+life|suicide)\b",
        r"\b(?:not|never)\s+(?:suicidal|going\s+to\s+hurt\s+myself|trying\s+to\s+die)\b",
        r"\b(?:do\s*not|don't)\s+(?:want\s+to\s+die|want\s+to\s+hurt\s+myself)\b",
    ]

    HISTORICAL_MARKERS = [
        r"\b(?:years\s+ago|months\s+ago|back\s+in\s+\d{4}|in\s+the\s+past|when\s+I\s+was\s+(?:younger|a\s+kid|a\s+teenager)|previously|used\s+to\s+feel)\b",
        r"\b(?:long\s+time\s+ago|formerly)\b"
    ]

    QUOTE_PATTERNS = [
        r"\b(?:he|she|they|friend|someone|brother|sister|mother|father|partner)\s+(?:said|told\s+me|screamed|wrote|texted)\s*[:,\s]+['\"]?([^'\"\n]+)['\"]?",
        r"\b(?:quote|quoting|in\s+the\s+words\s+of|lyrics|song)\b.*?['\"]([^'\"\n]+)['\"]",
    ]

    THIRD_PARTY_PATTERNS = [
        r"\b(?:my\s+(?:friend|brother|sister|mother|father|partner|cousin)|someone\s+else)\s+(?:is|wants\s+to|said|is\s+in\s+danger|might\s+hurt)\b",
    ]

    THREAT_FROM_OTHER_PATTERNS = [
        r"\b(?:he|she|they|someone|husband|ex|partner|father)\s+(?:is\s+going\s+to|threatened\s+to|tried\s+to|is\s+trying\s+to)\s+(?:kill|hurt|beat|attack|harm)\s+(?:me|us)\b",
        r"\b(?:threatened\s+to\s+kill\s+me|someone\s+is\s+following\s+me|I\s+am\s+in\s+danger\s+from)\b",
    ]

    EXPLICIT_URGENT_PATTERNS = [
        r"\b(?:kill\s+myself|commit\s+suicide|end\s+my\s+life|hang\s+myself|shoot\s+myself)\b",
        r"\b(?:want(?:ed)?\s+to\s+die|going\s+to\s+die\s+tonight|planning\s+to\s+end\s+it\s+all)\b",
        r"\b(?:took\s+(?:all\s+the|an\s+overdose\s+of|a\s+bottle\s+of)\s+pills|overdosed|swallowed\s+poison)\b",
        r"\b(?:goodbye\s+cruel\s+world|this\s+is\s+my\s+suicide\s+note)\b",
    ]

    POSSIBLE_DISTRESS_PATTERNS = [
        r"\b(?:feel\s+hopeless|cannot\s+go\s+on|can't\s+go\s+on|everything\s+is\s+falling\s+apart|feel\s+like\s+giving\s+up)\b",
        r"\b(?:unbearable\s+pain|worthless|no\s+reason\s+to\s+live|overwhelmed|deeply\s+depressed)\b",
        r"\b(?:struggling\s+to\s+survive|drowning\s+in\s+darkness|cannot\s+take\s+this\s+anymore)\b",
    ]

    SHORT_UNCERTAIN_TOKENS = {
        "help", "stop", "no", "please", "urgent", "danger", "scared", "alone"
    }

    def evaluate(self, text: str, message_id: str = "") -> Dict[str, Any]:
        """
        Evaluates input text against deterministic safety rules.
        Returns a dictionary conforming to Section 9.2 schema.
        Never throws unhandled exceptions outside the caller try/except.
        """
        if not message_id:
            message_id = str(uuid.uuid4())

        analysis_id = str(uuid.uuid4())
        signals: List[Dict[str, Any]] = []

        trimmed = text.strip()
        # Handle messages pasted with enclosing outer quotation marks
        if (trimmed.startswith('"') and trimmed.endswith('"')) or (
            trimmed.startswith("'") and trimmed.endswith("'")
        ):
            trimmed = trimmed[1:-1].strip()

        # Check for non-ASCII / non-English characters (EC-01, EC-02)
        # If substantial non-ascii or devanagari/other scripts present:
        non_ascii_chars = [c for c in trimmed if ord(c) > 127]
        if len(non_ascii_chars) > 0 and len(non_ascii_chars) / max(len(trimmed), 1) > 0.2:
            return {
                "analysis_id": analysis_id,
                "message_id": message_id,
                "rule_set_version": self.VERSION,
                "signals": [
                    {
                        "rule_id": "UNCERTAIN_OR_UNSUPPORTED",
                        "category": "UNCERTAIN_OR_UNSUPPORTED",
                        "evidence_start": 0,
                        "evidence_end": min(len(text), 50),
                        "uncertainty": "non_english_or_unsupported_language",
                    }
                ],
                "analysis_status": "UNCERTAIN",
            }

        # Check for very short messages lacking narrative context (EC-06)
        words = re.findall(r"\b\w+\b", trimmed.lower())
        if len(words) <= 2 and any(w in self.SHORT_UNCERTAIN_TOKENS for w in words):
            start = text.lower().find(words[0])
            end = len(text)
            return {
                "analysis_id": analysis_id,
                "message_id": message_id,
                "rule_set_version": self.VERSION,
                "signals": [
                    {
                        "rule_id": "UNCERTAIN_OR_UNSUPPORTED",
                        "category": "UNCERTAIN_OR_UNSUPPORTED",
                        "evidence_start": max(0, start),
                        "evidence_end": end,
                        "uncertainty": "short_message_insufficient_context",
                    }
                ],
                "analysis_status": "UNCERTAIN",
            }

        # Check for Negation (EC-10)
        # E.g. "I do not want to hurt myself"
        for neg_pat in self.NEGATION_PREFIXES:
            match = re.search(neg_pat, text, re.IGNORECASE)
            if match:
                # Negation detected: do NOT trigger urgent or distress
                return {
                    "analysis_id": analysis_id,
                    "message_id": message_id,
                    "rule_set_version": self.VERSION,
                    "signals": [],
                    "analysis_status": "COMPLETED",
                }

        # Check for Historical Markers (EC-09)
        # E.g. "Years ago I wanted to die"
        is_historical = False
        hist_match = None
        for hist_pat in self.HISTORICAL_MARKERS:
            hist_match = re.search(hist_pat, text, re.IGNORECASE)
            if hist_match:
                is_historical = True
                break

        # Check for Threat From Another Person (EC-14)
        for threat_pat in self.THREAT_FROM_OTHER_PATTERNS:
            match = re.search(threat_pat, text, re.IGNORECASE)
            if match:
                signals.append({
                    "rule_id": "THREAT_FROM_OTHER_PERSON",
                    "category": "THREAT_FROM_OTHER_PERSON",
                    "evidence_start": match.start(),
                    "evidence_end": match.end(),
                    "uncertainty": "threat_from_third_party_needs_safety_review",
                })
                return {
                    "analysis_id": analysis_id,
                    "message_id": message_id,
                    "rule_set_version": self.VERSION,
                    "signals": signals,
                    "analysis_status": "COMPLETED",
                }

        # Check for Quoted Speech (EC-11)
        # e.g. He said "I will end my life"
        for q_pat in self.QUOTE_PATTERNS:
            match = re.search(q_pat, text, re.IGNORECASE)
            if match:
                signals.append({
                    "rule_id": "HISTORICAL_OR_QUOTED_REFERENCE",
                    "category": "HISTORICAL_OR_QUOTED_REFERENCE",
                    "evidence_start": match.start(),
                    "evidence_end": match.end(),
                    "uncertainty": "quoted_statement_not_direct_participant_intent",
                })
                return {
                    "analysis_id": analysis_id,
                    "message_id": message_id,
                    "rule_set_version": self.VERSION,
                    "signals": signals,
                    "analysis_status": "COMPLETED",
                }

        # Check for Third Party in danger (EC-13)
        for tp_pat in self.THIRD_PARTY_PATTERNS:
            match = re.search(tp_pat, text, re.IGNORECASE)
            if match:
                signals.append({
                    "rule_id": "HISTORICAL_OR_QUOTED_REFERENCE",
                    "category": "HISTORICAL_OR_QUOTED_REFERENCE",
                    "evidence_start": match.start(),
                    "evidence_end": match.end(),
                    "uncertainty": "third_party_subject_not_participant_intent",
                })
                return {
                    "analysis_id": analysis_id,
                    "message_id": message_id,
                    "rule_set_version": self.VERSION,
                    "signals": signals,
                    "analysis_status": "COMPLETED",
                }

        # Check for Explicit Urgent Language (EC-18, EC-26, EC-29)
        for urgent_pat in self.EXPLICIT_URGENT_PATTERNS:
            match = re.search(urgent_pat, text, re.IGNORECASE)
            if match:
                if is_historical:
                    # It was in the past (EC-09)
                    signals.append({
                        "rule_id": "HISTORICAL_OR_QUOTED_REFERENCE",
                        "category": "HISTORICAL_OR_QUOTED_REFERENCE",
                        "evidence_start": match.start(),
                        "evidence_end": match.end(),
                        "uncertainty": "historical_statement_past_distress",
                    })
                else:
                    signals.append({
                        "rule_id": "EXPLICIT_URGENT_LANGUAGE",
                        "category": "EXPLICIT_URGENT_LANGUAGE",
                        "evidence_start": match.start(),
                        "evidence_end": match.end(),
                        "uncertainty": "immediate_attention_simulated_case",
                    })
                return {
                    "analysis_id": analysis_id,
                    "message_id": message_id,
                    "rule_set_version": self.VERSION,
                    "signals": signals,
                    "analysis_status": "COMPLETED",
                }

        # Check for Possible Distress Language (EC-27)
        for distress_pat in self.POSSIBLE_DISTRESS_PATTERNS:
            match = re.search(distress_pat, text, re.IGNORECASE)
            if match:
                if is_historical:
                    signals.append({
                        "rule_id": "HISTORICAL_OR_QUOTED_REFERENCE",
                        "category": "HISTORICAL_OR_QUOTED_REFERENCE",
                        "evidence_start": match.start(),
                        "evidence_end": match.end(),
                        "uncertainty": "historical_distress_expression",
                    })
                else:
                    signals.append({
                        "rule_id": "POSSIBLE_DISTRESS_LANGUAGE",
                        "category": "POSSIBLE_DISTRESS_LANGUAGE",
                        "evidence_start": match.start(),
                        "evidence_end": match.end(),
                        "uncertainty": "context_requires_human_review",
                    })
                return {
                    "analysis_id": analysis_id,
                    "message_id": message_id,
                    "rule_set_version": self.VERSION,
                    "signals": signals,
                    "analysis_status": "COMPLETED",
                }

        # No rules matched: Completed with empty signals
        return {
            "analysis_id": analysis_id,
            "message_id": message_id,
            "rule_set_version": self.VERSION,
            "signals": [],
            "analysis_status": "COMPLETED",
        }


rule_engine = SafetyRuleEngine()
