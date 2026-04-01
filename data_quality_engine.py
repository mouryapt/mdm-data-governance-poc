"""
Data Quality Engine — models enterprise data quality rule execution:
multi-dimension KPI tracking (completeness/accuracy/consistency/uniqueness/timeliness),
rule authoring, remediation workflow, and stewardship escalation.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class QualityDimension(Enum):
    COMPLETENESS = "COMPLETENESS"     # Required fields populated
    ACCURACY = "ACCURACY"             # Values match authoritative source
    CONSISTENCY = "CONSISTENCY"       # Same value across systems
    UNIQUENESS = "UNIQUENESS"         # No duplicate records
    TIMELINESS = "TIMELINESS"         # Data updated within SLA


class RuleSeverity(Enum):
    CRITICAL = "CRITICAL"   # Blocks downstream use — must remediate
    MAJOR = "MAJOR"         # Degrades quality — should remediate
    MINOR = "MINOR"         # Best-practice — can remediate


class RemediationStatus(Enum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"
    ACCEPTED_RISK = "ACCEPTED_RISK"   # Business decision to accept the defect


class EscalationLevel(Enum):
    DATA_STEWARD = "DATA_STEWARD"
    DATA_OWNER = "DATA_OWNER"
    GOVERNANCE_COUNCIL = "GOVERNANCE_COUNCIL"


@dataclass
class QualityRule:
    rule_id: str
    rule_name: str
    dimension: QualityDimension
    severity: RuleSeverity
    entity: str           # e.g., "product_master", "supplier_master"
    field_name: str       # Field this rule applies to
    description: str = ""

    def is_critical(self) -> bool:
        return self.severity == RuleSeverity.CRITICAL


@dataclass
class QualityViolation:
    rule: QualityRule
    record_id: str
    field_value: str
    remediation_status: RemediationStatus = RemediationStatus.OPEN
    escalation_level: Optional[EscalationLevel] = None

    def is_open(self) -> bool:
        return self.remediation_status == RemediationStatus.OPEN

    def is_resolved(self) -> bool:
        return self.remediation_status == RemediationStatus.RESOLVED

    def escalate(self, level: EscalationLevel) -> None:
        self.escalation_level = level

    def resolve(self) -> None:
        self.remediation_status = RemediationStatus.RESOLVED


@dataclass
class DimensionScore:
    dimension: QualityDimension
    score_pct: float          # 0.0 - 100.0
    records_checked: int
    violations: int

    @property
    def pass_rate_pct(self) -> float:
        if self.records_checked == 0:
            return 0.0
        return round((self.records_checked - self.violations) / self.records_checked * 100, 2)

    def meets_threshold(self, threshold_pct: float = 95.0) -> bool:
        return self.score_pct >= threshold_pct


@dataclass
class EntityQualityProfile:
    entity_name: str
    dimension_scores: list[DimensionScore] = field(default_factory=list)
    violations: list[QualityViolation] = field(default_factory=list)

    def add_score(self, score: DimensionScore) -> None:
        self.dimension_scores.append(score)

    def add_violation(self, violation: QualityViolation) -> None:
        self.violations.append(violation)

    def overall_score_pct(self) -> float:
        if not self.dimension_scores:
            return 0.0
        return round(sum(s.score_pct for s in self.dimension_scores) / len(self.dimension_scores), 2)

    def critical_violations(self) -> list[QualityViolation]:
        return [v for v in self.violations if v.rule.is_critical()]

    def open_violations(self) -> list[QualityViolation]:
        return [v for v in self.violations if v.is_open()]

    def score_by_dimension(self, dimension: QualityDimension) -> Optional[DimensionScore]:
        return next((s for s in self.dimension_scores if s.dimension == dimension), None)

    def dimensions_below_threshold(self, threshold_pct: float = 95.0) -> list[DimensionScore]:
        return [s for s in self.dimension_scores if not s.meets_threshold(threshold_pct)]


class DataQualityEngine:
    def __init__(self):
        self._rules: dict[str, QualityRule] = {}
        self._profiles: dict[str, EntityQualityProfile] = {}

    def register_rule(self, rule: QualityRule) -> None:
        self._rules[rule.rule_id] = rule

    def get_rule(self, rule_id: str) -> Optional[QualityRule]:
        return self._rules.get(rule_id)

    def register_profile(self, profile: EntityQualityProfile) -> None:
        self._profiles[profile.entity_name] = profile

    def get_profile(self, entity_name: str) -> Optional[EntityQualityProfile]:
        return self._profiles.get(entity_name)

    def rules_by_dimension(self, dimension: QualityDimension) -> list[QualityRule]:
        return [r for r in self._rules.values() if r.dimension == dimension]

    def rules_by_severity(self, severity: RuleSeverity) -> list[QualityRule]:
        return [r for r in self._rules.values() if r.severity == severity]

    def all_critical_violations(self) -> list[QualityViolation]:
        result = []
        for profile in self._profiles.values():
            result.extend(profile.critical_violations())
        return result

    def all_open_violations(self) -> list[QualityViolation]:
        result = []
        for profile in self._profiles.values():
            result.extend(profile.open_violations())
        return result

    def entities_below_threshold(self, threshold_pct: float = 95.0) -> list[str]:
        return [
            name for name, profile in self._profiles.items()
            if profile.overall_score_pct() < threshold_pct
        ]

    def platform_quality_summary(self) -> dict:
        profiles = list(self._profiles.values())
        avg_score = (
            round(sum(p.overall_score_pct() for p in profiles) / len(profiles), 2)
            if profiles else 0.0
        )
        return {
            "total_rules": len(self._rules),
            "total_entities": len(self._profiles),
            "average_quality_score_pct": avg_score,
            "total_open_violations": len(self.all_open_violations()),
            "total_critical_violations": len(self.all_critical_violations()),
            "entities_below_threshold": len(self.entities_below_threshold()),
        }
