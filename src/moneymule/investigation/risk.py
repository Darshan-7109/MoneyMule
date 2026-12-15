from dataclasses import dataclass

from moneymule.investigation.engine import AccountInvestigation


@dataclass(frozen=True)
class RiskAssessment:
    account_id: str
    score: int
    priority: str
    family_scores: tuple[tuple[str, int], ...]
    signal_families: tuple[str, ...]
    supporting_signals: tuple[str, ...]
    anomaly_context: str | None
    candidate_roles: tuple[str, ...]
    explanation: str
    limitations: tuple[str, ...]
    requires_human_review: bool


_LIMITATIONS = (
    ("The score is a deterministic investigation-priority heuristic, "
    "not a probability of financial crime."),
    ("Weights and thresholds are provisional and have not been "
    "calibrated against real-world investigation outcomes."),
    "Correlated signals may still overlap despite family-level caps.",
    ("Anomaly detection identifies deviation from modeled behavior, "
    "not criminal activity."),
    "Candidate roles are hypotheses and may have legitimate explanations.",
    "Human review is required before drawing conclusions or taking action.",
)

_BEHAVIORAL_PATTERNS = {
    "funnel_candidate",
    "rapid_pass_through_candidate",
    "burst_and_drain_candidate",
}

_TEMPORAL_INDICATORS = {
    "temporal_burst_indicator",
}


def _priority_for_score(score: int) -> str:
    if score >= 75:
        return "HIGH"
    if score >= 50:
        return "ELEVATED"
    if score >= 25:
        return "MODERATE"
    return "LOW"


def assess_account_risk(
    investigation: AccountInvestigation,
) -> RiskAssessment:
    """Calculate a transparent heuristic review-priority score."""

    report = investigation.report

    if report.transaction_count == 0:
        return RiskAssessment(
            account_id=investigation.account_id,
            score=0,
            priority="INSUFFICIENT_DATA",
            family_scores=(),
            signal_families=(),
            supporting_signals=(),
            anomaly_context=None,
            candidate_roles=(),
            explanation=(
                "No directly associated transactions were available "
                "for assessment."
            ),
            limitations=_LIMITATIONS,
            requires_human_review=True,
        )

    indicators = investigation.indicators.get("indicator_names", [])

    if not isinstance(indicators, (list, tuple, set)):
        indicators = []

    indicator_names = tuple(
        sorted(
            {
                name
                for name in indicators
                if isinstance(name, str)
            }
        )
    )

    behavioral_patterns = (
        _BEHAVIORAL_PATTERNS.intersection(indicator_names)
    )

    # Behavioral: 10 points per distinct recognized pattern, capped at 30.
    behavioral_score = min(30, len(behavioral_patterns) * 10)

    roles = tuple(
        sorted(
            {
                role.role
                for role in report.candidate_roles
                if isinstance(role.role, str)
            }
        )
    )

    # Candidate roles are weak hypotheses, so their contribution is capped.
    network_score = min(10, 5 + 2 * (len(roles) - 1)) if roles else 0

    # Temporal evidence uses capped tiers rather than raw event counts.
    sequence_count = max(0, report.temporal_sequence_count)

    if sequence_count == 0:
        temporal_score = 0
    elif sequence_count == 1:
        temporal_score = 8
    elif sequence_count <= 4:
        temporal_score = 14
    else:
        temporal_score = 20

    anomaly_score = 10 if investigation.is_anomaly is True else 0

    family_scores = {
        "behavioral_patterns": behavioral_score,
        "network_role_hypotheses": network_score,
        "temporal_evidence": temporal_score,
        "statistical_anomaly": anomaly_score,
    }

    # Corroboration bonus for multiple distinct active evidence families.
    active_families = sum(
        score > 0 for score in family_scores.values()
    )

    if active_families >= 4:
        corroboration_score = 15
    elif active_families == 3:
        corroboration_score = 10
    elif active_families == 2:
        corroboration_score = 5
    else:
        corroboration_score = 0

    family_scores["independent_corroboration"] = corroboration_score

    total_score = min(100, sum(family_scores.values()))
    priority = _priority_for_score(total_score)

    signal_families = tuple(
        sorted(
            family
            for family, score in family_scores.items()
            if score > 0
        )
    )

    supporting_signals = []

    for pattern in sorted(behavioral_patterns):
        supporting_signals.append(
            f"Behavioral pattern candidate: {pattern}"
        )

    for role in roles:
        supporting_signals.append(
            f"Candidate network role hypothesis: {role}"
        )

    if sequence_count:
        supporting_signals.append(
            f"{sequence_count} temporally proximate "
            "inflow/outflow pair(s) detected."
        )

    if investigation.is_anomaly is True:
        supporting_signals.append(
            "Isolation Forest marked the account as anomalous."
        )

    anomaly_context = None

    if investigation.is_anomaly is True:
        anomaly_context = (
            "Flagged as anomalous by Isolation Forest. "
            f"Raw anomaly score: {investigation.anomaly_score!r}; "
            f"rank: {investigation.anomaly_rank!r}. "
            "This score is not a probability."
        )
    elif investigation.is_anomaly is False:
        anomaly_context = (
            "Not flagged by Isolation Forest. This does not rule "
            "out suspicious behavior."
        )

    contribution_text = ", ".join(
        f"{family}={score}"
        for family, score in family_scores.items()
    )

    explanation = (
        f"{priority} review priority: {total_score}/100. "
        f"Family contributions: {contribution_text}. "
        "This is a triage score, not a finding of wrongdoing."
    )

    return RiskAssessment(
        account_id=investigation.account_id,
        score=total_score,
        priority=priority,
        family_scores=tuple(family_scores.items()),
        signal_families=signal_families,
        supporting_signals=tuple(sorted(set(supporting_signals))),
        anomaly_context=anomaly_context,
        candidate_roles=roles,
        explanation=explanation,
        limitations=_LIMITATIONS,
        requires_human_review=True,
    )
