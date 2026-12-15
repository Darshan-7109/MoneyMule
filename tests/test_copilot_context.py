
import pytest

from moneymule.investigation.copilot_context import (
    build_copilot_context,
)


def make_assessment():
    return {
        "account_id": "ACC001",
        "risk": {
            "account_id": "ACC001",
            "score": 75,
            "priority": "HIGH",
            "family_scores": {"behavioral_patterns": 20},
            "signal_families": ["behavioral_patterns"],
            "supporting_signals": ["funnel_candidate"],
            "anomaly_context": None,
            "candidate_roles": ["intermediary_candidate"],
            "explanation": "High review priority.",
            "limitations": ["Heuristic score only."],
            "requires_human_review": True,
            "unexpected_field": "must not pass through",
        },
        "explanation": {
            "overall_summary": "Multiple activity patterns observed.",
            "findings": [{"title": "Pattern detected"}],
            "limitations": ["Context is incomplete."],
        },
        "evidence": {
            "transactions": [
                {
                    "transaction_id": "TX001",
                    "account_id": "ACC001",
                    "direction": "incoming",
                    "counterparty": "ACC002",
                    "amount": "5000",
                    "currency": "INR",
                    "timestamp": "2026-01-01T10:00:00Z",
                    "channel": "UPI",
                    "transaction_type": "transfer",
                    "private_extra": "must not pass through",
                },
            ],
            "temporal_sequences": [
                {
                    "incoming_transaction_id": "TX001",
                    "outgoing_transaction_id": "TX002",
                    "incoming_counterparty": "ACC002",
                    "outgoing_counterparty": "ACC003",
                    "incoming_amount": "5000",
                    "outgoing_amount": "4800",
                    "incoming_timestamp": "2026-01-01T10:00:00Z",
                    "outgoing_timestamp": "2026-01-01T10:10:00Z",
                    "elapsed_minutes": 10,
                    "window_minutes": 60,
                    "evidence_type": "temporally_proximate_inflow_outflow",
                },
            ],
            "graph_evidence": {"nodes": [], "edges": []},
        },
    }


def test_builds_context_from_serialized_assessment():
    context = build_copilot_context(make_assessment())

    assert context["account_id"] == "ACC001"
    assert context["risk"]["score"] == 75
    assert context["risk"]["priority"] == "HIGH"
    assert context["explanation"]["overall_summary"]
    assert len(context["evidence"]["transactions"]) == 1
    assert context["analyst_constraints"]
    assert context["risk"]["requires_human_review"] is True


def test_context_whitelists_risk_and_transaction_fields():
    context = build_copilot_context(make_assessment())

    assert "unexpected_field" not in context["risk"]
    assert "private_extra" not in context["evidence"]["transactions"][0]


def test_transaction_and_temporal_evidence_are_bounded():
    assessment = make_assessment()
    assessment["evidence"]["transactions"] *= 3
    assessment["evidence"]["temporal_sequences"] *= 3

    context = build_copilot_context(
        assessment,
        max_transactions=2,
        max_temporal_sequences=1,
    )

    evidence = context["evidence"]

    assert len(evidence["transactions"]) == 2
    assert evidence["transaction_count"] == 3
    assert evidence["transactions_truncated"] is True

    assert len(evidence["temporal_sequences"]) == 1
    assert evidence["temporal_sequence_count"] == 3
    assert evidence["temporal_sequences_truncated"] is True


def test_does_not_mark_evidence_truncated_when_within_limits():
    context = build_copilot_context(make_assessment())

    evidence = context["evidence"]

    assert evidence["transactions_truncated"] is False
    assert evidence["temporal_sequences_truncated"] is False


def test_missing_required_section_raises_value_error():
    assessment = make_assessment()
    del assessment["risk"]

    with pytest.raises(ValueError, match="missing required sections"):
        build_copilot_context(assessment)


def test_non_dictionary_assessment_raises_type_error():
    with pytest.raises(TypeError, match="assessment must be a dictionary"):
        build_copilot_context("invalid")


def test_non_list_transactions_raise_type_error():
    assessment = make_assessment()
    assessment["evidence"]["transactions"] = {}

    with pytest.raises(TypeError, match="transactions must be a list"):
        build_copilot_context(assessment)


def test_non_positive_limits_raise_value_error():
    with pytest.raises(ValueError, match="max_transactions"):
        build_copilot_context(make_assessment(), max_transactions=0)

    with pytest.raises(ValueError, match="max_temporal_sequences"):
        build_copilot_context(
            make_assessment(),
            max_temporal_sequences=0,
        )
