"""Tests for GovernanceFramework — glossary, ownership, policies, lineage."""

import pytest
from governance_framework import (
    GovernanceFramework, GlossaryTerm, DataOwnership, DataPolicy, LineageNode,
    DataDomain, StewardshipRole, PolicyStatus, ClassificationLevel
)


@pytest.fixture
def framework():
    gf = GovernanceFramework("ConsumerHealthcare-MDM-2024")

    # Glossary
    gf.add_term(GlossaryTerm("T001", "Product SKU", DataDomain.PRODUCT,
                              "Unique identifier for a sellable product variant",
                              synonyms=["SKU", "Article Number"], owner="data-eng"))
    gf.add_term(GlossaryTerm("T002", "Vendor Master", DataDomain.SUPPLIER,
                              "Canonical record for a supplier entity in SAP",
                              synonyms=["Supplier Record"]))
    gf.add_term(GlossaryTerm("T003", "Brand Hierarchy", DataDomain.PRODUCT,
                              "Taxonomy structure for brand, sub-brand, and product line"))

    # Ownership
    gf.register_ownership(DataOwnership("product_master", DataDomain.PRODUCT,
                                         "Sarah Chen", StewardshipRole.DATA_OWNER,
                                         steward_name="John Smith",
                                         classification=ClassificationLevel.INTERNAL))
    gf.register_ownership(DataOwnership("supplier_master", DataDomain.SUPPLIER,
                                         "Mark Davis", StewardshipRole.DATA_OWNER,
                                         classification=ClassificationLevel.CONFIDENTIAL))  # no steward

    # Policies
    pol1 = DataPolicy("POL001", "Product Data Completeness Standard", DataDomain.PRODUCT,
                       "All product records must have name, brand, and category populated",
                       PolicyStatus.ACTIVE, enforced_entities=["product_master"])
    pol2 = DataPolicy("POL002", "Supplier Onboarding Governance", DataDomain.SUPPLIER,
                       "New suppliers require data steward approval before activation",
                       PolicyStatus.DRAFT, enforced_entities=["supplier_master"])
    gf.register_policy(pol1)
    gf.register_policy(pol2)

    # Lineage
    src = LineageNode("N001", "SAP", "material_master", is_source=True)
    mid = LineageNode("N002", "Databricks", "product_silver", upstream_nodes=["N001"])
    tgt = LineageNode("N003", "PowerBI", "product_report", is_target=True, upstream_nodes=["N002"])
    gf.register_node(src)
    gf.register_node(mid)
    gf.register_node(tgt)

    return gf


# --- GlossaryTerm ---

class TestGlossaryTerm:
    def test_has_synonym_true(self, framework):
        term = framework.get_term("T001")
        assert term.has_synonym("SKU") is True

    def test_has_synonym_case_insensitive(self, framework):
        term = framework.get_term("T001")
        assert term.has_synonym("sku") is True

    def test_has_synonym_false(self, framework):
        term = framework.get_term("T001")
        assert term.has_synonym("GTIN") is False


# --- DataOwnership ---

class TestDataOwnership:
    def test_has_steward_true(self, framework):
        ownership = framework.get_ownership("product_master")
        assert ownership.has_steward() is True

    def test_has_steward_false_no_steward(self, framework):
        ownership = framework.get_ownership("supplier_master")
        assert ownership.has_steward() is False

    def test_is_confidential_or_above_true(self, framework):
        ownership = framework.get_ownership("supplier_master")
        assert ownership.is_confidential_or_above() is True

    def test_is_confidential_or_above_false_internal(self, framework):
        ownership = framework.get_ownership("product_master")
        assert ownership.is_confidential_or_above() is False


# --- DataPolicy ---

class TestDataPolicy:
    def test_is_active_true(self, framework):
        pol = framework.get_policy("POL001")
        assert pol.is_active() is True

    def test_is_active_false_draft(self, framework):
        pol = framework.get_policy("POL002")
        assert pol.is_active() is False

    def test_applies_to_true(self, framework):
        pol = framework.get_policy("POL001")
        assert pol.applies_to("product_master") is True

    def test_applies_to_false(self, framework):
        pol = framework.get_policy("POL001")
        assert pol.applies_to("supplier_master") is False

    def test_entity_count(self, framework):
        pol = framework.get_policy("POL001")
        assert pol.entity_count() == 1


# --- LineageNode ---

class TestLineageNode:
    def test_has_upstream_true(self, framework):
        node = framework.get_node("N002")
        assert node.has_upstream() is True

    def test_has_upstream_false_source(self, framework):
        node = framework.get_node("N001")
        assert node.has_upstream() is False


# --- GovernanceFramework ---

class TestGovernanceFramework:
    def test_get_term(self, framework):
        term = framework.get_term("T001")
        assert term is not None
        assert term.term_name == "Product SKU"

    def test_get_nonexistent_term(self, framework):
        assert framework.get_term("T999") is None

    def test_terms_by_domain(self, framework):
        product_terms = framework.terms_by_domain(DataDomain.PRODUCT)
        assert len(product_terms) == 2

    def test_get_ownership(self, framework):
        o = framework.get_ownership("product_master")
        assert o is not None
        assert o.owner_name == "Sarah Chen"

    def test_entities_by_domain(self, framework):
        product_entities = framework.entities_by_domain(DataDomain.PRODUCT)
        assert len(product_entities) == 1

    def test_entities_without_steward(self, framework):
        no_steward = framework.entities_without_steward()
        assert len(no_steward) == 1
        assert no_steward[0].entity_name == "supplier_master"

    def test_restricted_entities(self, framework):
        restricted = framework.restricted_entities()
        assert len(restricted) == 0  # highest is CONFIDENTIAL, not RESTRICTED

    def test_active_policies(self, framework):
        active = framework.active_policies()
        assert len(active) == 1
        assert active[0].policy_id == "POL001"

    def test_policies_for_entity(self, framework):
        policies = framework.policies_for_entity("product_master")
        assert len(policies) == 1

    def test_source_nodes(self, framework):
        sources = framework.source_nodes()
        assert len(sources) == 1
        assert sources[0].system_name == "SAP"

    def test_target_nodes(self, framework):
        targets = framework.target_nodes()
        assert len(targets) == 1
        assert targets[0].system_name == "PowerBI"

    def test_upstream_nodes_for(self, framework):
        upstream = framework.upstream_nodes_for("N003")
        assert len(upstream) == 1
        assert upstream[0].node_id == "N002"

    def test_upstream_nodes_for_source(self, framework):
        upstream = framework.upstream_nodes_for("N001")
        assert len(upstream) == 0

    def test_governance_summary_structure(self, framework):
        summary = framework.governance_summary()
        assert "glossary_terms" in summary
        assert "owned_entities" in summary
        assert "active_policies" in summary
        assert "lineage_nodes" in summary

    def test_governance_summary_values(self, framework):
        summary = framework.governance_summary()
        assert summary["glossary_terms"] == 3
        assert summary["owned_entities"] == 2
        assert summary["active_policies"] == 1
        assert summary["lineage_nodes"] == 3
        assert summary["entities_without_steward"] == 1
