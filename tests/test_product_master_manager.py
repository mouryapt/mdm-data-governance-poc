"""Tests for ProductMasterManager — product hierarchy, variants, golden records, duplicates."""

import pytest
from product_master_manager import (
    ProductMasterManager, ProductRecord, ProductVariant, PackagingConfig,
    MatchResult, ProductStatus, PackagingLevel, MatchConfidence
)


@pytest.fixture
def manager():
    mgr = ProductMasterManager()
    p1 = ProductRecord("P001", "Paracetamol 500mg Tablets", "HealthBrand", "Analgesic", "Tablets",
                        "SAP", ProductStatus.ACTIVE, is_golden_record=True)
    p1.add_variant(ProductVariant("V001", "P001", "pack_size", "16 tablets", ProductStatus.ACTIVE))
    p1.add_variant(ProductVariant("V002", "P001", "pack_size", "32 tablets", ProductStatus.ACTIVE))

    p2 = ProductRecord("P002", "Paracetamol 500mg Tabs", "HealthBrand", "Analgesic", "Tablets",
                        "ERP", ProductStatus.ACTIVE)

    p3 = ProductRecord("P003", "Vitamin C 1000mg", "NutriCo", "Vitamins", "Capsules",
                        "SAP", ProductStatus.DISCONTINUED)

    p4 = ProductRecord("P004", "Paracetamol 500mg Tablets", "HealthBrand", "Analgesic", "Tablets",
                        "CRM", ProductStatus.ACTIVE)  # exact name match with P001

    mgr.register(p1)
    mgr.register(p2)
    mgr.register(p3)
    mgr.register(p4)
    return mgr


# --- PackagingConfig ---

class TestPackagingConfig:
    def test_is_trade_unit_case(self):
        cfg = PackagingConfig(PackagingLevel.CASE, 12, "5060123456789")
        assert cfg.is_trade_unit() is True

    def test_is_trade_unit_pallet(self):
        cfg = PackagingConfig(PackagingLevel.PALLET, 48)
        assert cfg.is_trade_unit() is True

    def test_not_trade_unit_individual(self):
        cfg = PackagingConfig(PackagingLevel.UNIT, 1, "5060123456001")
        assert cfg.is_trade_unit() is False


# --- ProductVariant ---

class TestProductVariant:
    def test_is_active(self):
        v = ProductVariant("V1", "P1", "size", "200ml", ProductStatus.ACTIVE)
        assert v.is_active() is True

    def test_is_not_active_discontinued(self):
        v = ProductVariant("V1", "P1", "size", "200ml", ProductStatus.DISCONTINUED)
        assert v.is_active() is False

    def test_add_packaging_and_levels(self):
        v = ProductVariant("V1", "P1", "size", "100ml")
        v.add_packaging(PackagingConfig(PackagingLevel.UNIT, 1))
        v.add_packaging(PackagingConfig(PackagingLevel.CASE, 12))
        levels = v.packaging_levels()
        assert PackagingLevel.UNIT in levels
        assert PackagingLevel.CASE in levels


# --- ProductRecord ---

class TestProductRecord:
    def test_is_active(self, manager):
        p = manager.get("P001")
        assert p.is_active() is True

    def test_is_not_active_discontinued(self, manager):
        p = manager.get("P003")
        assert p.is_active() is False

    def test_is_not_duplicate_by_default(self, manager):
        p = manager.get("P001")
        assert p.is_duplicate() is False

    def test_active_variant_count(self, manager):
        p = manager.get("P001")
        assert p.active_variant_count() == 2

    def test_full_hierarchy(self, manager):
        p = manager.get("P001")
        assert "Analgesic" in p.full_hierarchy()
        assert "HealthBrand" in p.full_hierarchy()


# --- ProductMasterManager ---

class TestProductMasterManager:
    def test_get_product(self, manager):
        p = manager.get("P001")
        assert p is not None
        assert p.product_name == "Paracetamol 500mg Tablets"

    def test_get_nonexistent_none(self, manager):
        assert manager.get("X999") is None

    def test_golden_records(self, manager):
        golden = manager.golden_records()
        assert len(golden) == 1
        assert golden[0].product_id == "P001"

    def test_active_products(self, manager):
        active = manager.active_products()
        assert len(active) == 3  # P001, P002, P004 (P003 is discontinued)

    def test_by_category(self, manager):
        analgesics = manager.by_category("Analgesic")
        assert len(analgesics) == 3

    def test_by_brand(self, manager):
        healthbrand = manager.by_brand("HealthBrand")
        assert len(healthbrand) == 3

    def test_by_source_system(self, manager):
        sap = manager.by_source_system("SAP")
        assert len(sap) == 2

    def test_mark_as_duplicate(self, manager):
        result = manager.mark_as_duplicate("P004", "P001")
        assert result is True
        assert manager.get("P004").is_duplicate() is True
        assert manager.get("P004").duplicate_of == "P001"

    def test_mark_as_duplicate_nonexistent_fails(self, manager):
        assert manager.mark_as_duplicate("X999", "P001") is False

    def test_mark_self_as_duplicate_fails(self, manager):
        assert manager.mark_as_duplicate("P001", "P001") is False

    def test_promote_to_golden(self, manager):
        assert manager.promote_to_golden("P002") is True
        assert manager.get("P002").is_golden_record is True

    def test_promote_nonexistent_fails(self, manager):
        assert manager.promote_to_golden("X999") is False

    def test_find_potential_duplicates_exact_match(self, manager):
        # P001 and P004 have identical name, brand, category
        results = manager.find_potential_duplicates()
        assert len(results) >= 1
        ids = [(r.record_a_id, r.record_b_id) for r in results]
        assert any("P001" in pair and "P004" in pair for pair in ids)

    def test_summary_structure(self, manager):
        s = manager.summary()
        assert "total_products" in s
        assert "golden_records" in s
        assert "duplicates" in s
        assert s["total_products"] == 4

    def test_duplicates_list_after_marking(self, manager):
        manager.mark_as_duplicate("P002", "P001")
        assert len(manager.duplicates()) == 1
