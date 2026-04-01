"""Tests for DataQualityEngine — quality rules, dimension scores, violations, remediation."""

import pytest
from data_quality_engine import (
    DataQualityEngine, EntityQualityProfile, QualityRule, QualityViolation,
    DimensionScore, QualityDimension, RuleSeverity, RemediationStatus, EscalationLevel
)


@pytest.fixture
def engine():
    dqe = DataQualityEngine()

    # Rules
    r1 = QualityRule("R001", "Product name not null", QualityDimension.COMPLETENESS,
                     RuleSeverity.CRITICAL, "product_master", "product_name")
    r2 = QualityRule("R002", "Brand code valid", QualityDimension.ACCURACY,
                     RuleSeverity.MAJOR, "product_master", "brand_code")
    r3 = QualityRule("R003", "No duplicate product IDs", QualityDimension.UNIQUENESS,
                     RuleSeverity.CRITICAL, "product_master", "product_id")
    dqe.register_rule(r1)
    dqe.register_rule(r2)
    dqe.register_rule(r3)

    # Profile
    profile = EntityQualityProfile("product_master")
    profile.add_score(DimensionScore(QualityDimension.COMPLETENESS, 98.5, 10000, 150))
    profile.add_score(DimensionScore(QualityDimension.ACCURACY, 92.0, 10000, 800))
    profile.add_score(DimensionScore(QualityDimension.UNIQUENESS, 99.8, 10000, 20))

    v1 = QualityViolation(r1, "P-9999", "")  # empty product name — CRITICAL
    v2 = QualityViolation(r2, "P-8888", "INVALID_BRAND")  # bad brand code — MAJOR
    profile.add_violation(v1)
    profile.add_violation(v2)

    dqe.register_profile(profile)
    return dqe


# --- DimensionScore ---

class TestDimensionScore:
    def test_pass_rate_pct(self):
        score = DimensionScore(QualityDimension.COMPLETENESS, 95.0, 1000, 50)
        assert score.pass_rate_pct == 95.0

    def test_pass_rate_zero_records(self):
        score = DimensionScore(QualityDimension.COMPLETENESS, 0.0, 0, 0)
        assert score.pass_rate_pct == 0.0

    def test_meets_threshold_true(self):
        score = DimensionScore(QualityDimension.COMPLETENESS, 98.0, 1000, 20)
        assert score.meets_threshold(95.0) is True

    def test_meets_threshold_false(self):
        score = DimensionScore(QualityDimension.ACCURACY, 88.0, 1000, 120)
        assert score.meets_threshold(95.0) is False


# --- QualityRule ---

class TestQualityRule:
    def test_is_critical(self):
        r = QualityRule("R1", "test", QualityDimension.COMPLETENESS, RuleSeverity.CRITICAL, "entity", "field")
        assert r.is_critical() is True

    def test_is_not_critical_major(self):
        r = QualityRule("R1", "test", QualityDimension.ACCURACY, RuleSeverity.MAJOR, "entity", "field")
        assert r.is_critical() is False


# --- QualityViolation ---

class TestQualityViolation:
    def test_is_open_by_default(self):
        rule = QualityRule("R1", "test", QualityDimension.COMPLETENESS, RuleSeverity.CRITICAL, "e", "f")
        v = QualityViolation(rule, "rec-001", "")
        assert v.is_open() is True

    def test_resolve_violation(self):
        rule = QualityRule("R1", "test", QualityDimension.COMPLETENESS, RuleSeverity.CRITICAL, "e", "f")
        v = QualityViolation(rule, "rec-001", "")
        v.resolve()
        assert v.is_resolved() is True
        assert v.is_open() is False

    def test_escalate_violation(self):
        rule = QualityRule("R1", "test", QualityDimension.COMPLETENESS, RuleSeverity.CRITICAL, "e", "f")
        v = QualityViolation(rule, "rec-001", "")
        v.escalate(EscalationLevel.DATA_OWNER)
        assert v.escalation_level == EscalationLevel.DATA_OWNER


# --- EntityQualityProfile ---

class TestEntityQualityProfile:
    def test_overall_score_pct(self, engine):
        profile = engine.get_profile("product_master")
        expected = round((98.5 + 92.0 + 99.8) / 3, 2)
        assert profile.overall_score_pct() == pytest.approx(expected, abs=0.01)

    def test_overall_score_empty(self):
        profile = EntityQualityProfile("empty_entity")
        assert profile.overall_score_pct() == 0.0

    def test_critical_violations(self, engine):
        profile = engine.get_profile("product_master")
        critical = profile.critical_violations()
        assert len(critical) == 1  # only R001 is CRITICAL

    def test_open_violations(self, engine):
        profile = engine.get_profile("product_master")
        assert len(profile.open_violations()) == 2

    def test_score_by_dimension(self, engine):
        profile = engine.get_profile("product_master")
        score = profile.score_by_dimension(QualityDimension.COMPLETENESS)
        assert score is not None
        assert score.score_pct == 98.5

    def test_score_by_dimension_not_found(self, engine):
        profile = engine.get_profile("product_master")
        assert profile.score_by_dimension(QualityDimension.TIMELINESS) is None

    def test_dimensions_below_threshold(self, engine):
        profile = engine.get_profile("product_master")
        below = profile.dimensions_below_threshold(threshold_pct=95.0)
        assert len(below) == 1  # only ACCURACY at 92.0


# --- DataQualityEngine ---

class TestDataQualityEngine:
    def test_get_rule(self, engine):
        rule = engine.get_rule("R001")
        assert rule is not None
        assert rule.rule_name == "Product name not null"

    def test_get_nonexistent_rule(self, engine):
        assert engine.get_rule("R999") is None

    def test_rules_by_dimension(self, engine):
        completeness = engine.rules_by_dimension(QualityDimension.COMPLETENESS)
        assert len(completeness) == 1

    def test_rules_by_severity_critical(self, engine):
        critical = engine.rules_by_severity(RuleSeverity.CRITICAL)
        assert len(critical) == 2

    def test_get_profile(self, engine):
        profile = engine.get_profile("product_master")
        assert profile is not None

    def test_get_nonexistent_profile(self, engine):
        assert engine.get_profile("nonexistent") is None

    def test_all_critical_violations(self, engine):
        critical = engine.all_critical_violations()
        assert len(critical) == 1

    def test_all_open_violations(self, engine):
        open_v = engine.all_open_violations()
        assert len(open_v) == 2

    def test_entities_below_threshold(self, engine):
        # product_master has ACCURACY at 92%, overall ~96.8% — above 95 threshold
        below = engine.entities_below_threshold(threshold_pct=97.0)
        assert "product_master" in below

    def test_platform_quality_summary_structure(self, engine):
        summary = engine.platform_quality_summary()
        assert "total_rules" in summary
        assert "average_quality_score_pct" in summary
        assert "total_open_violations" in summary
        assert "total_critical_violations" in summary

    def test_platform_quality_summary_values(self, engine):
        summary = engine.platform_quality_summary()
        assert summary["total_rules"] == 3
        assert summary["total_open_violations"] == 2
        assert summary["total_critical_violations"] == 1

    def test_empty_engine_summary(self):
        dqe = DataQualityEngine()
        summary = dqe.platform_quality_summary()
        assert summary["average_quality_score_pct"] == 0.0
