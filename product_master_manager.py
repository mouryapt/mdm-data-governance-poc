"""
Product Master Manager — models enterprise product master data management:
product hierarchy taxonomy, variant/packaging lifecycle, golden record
entity resolution, and duplicate detection.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class ProductStatus(Enum):
    ACTIVE = "ACTIVE"
    DISCONTINUED = "DISCONTINUED"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    ARCHIVED = "ARCHIVED"


class PackagingLevel(Enum):
    UNIT = "UNIT"           # Individual item
    INNER = "INNER"         # Inner pack
    CASE = "CASE"           # Shipping case
    PALLET = "PALLET"       # Trade/retail pallet


class DataDomain(Enum):
    PRODUCT = "PRODUCT"
    SUPPLIER = "SUPPLIER"
    CUSTOMER = "CUSTOMER"
    LOCATION = "LOCATION"
    FINANCE = "FINANCE"


class MatchConfidence(Enum):
    EXACT = "EXACT"         # 100% — deterministic key match
    HIGH = "HIGH"           # 90-99% — probabilistic match
    MEDIUM = "MEDIUM"       # 70-89% — possible duplicate
    LOW = "LOW"             # <70% — distinct records


@dataclass
class PackagingConfig:
    level: PackagingLevel
    units_per_pack: int
    barcode: str = ""
    description: str = ""

    def is_trade_unit(self) -> bool:
        return self.level in (PackagingLevel.CASE, PackagingLevel.PALLET)


@dataclass
class ProductVariant:
    variant_id: str
    parent_product_id: str
    variant_attribute: str    # e.g., "size", "flavour", "strength"
    variant_value: str        # e.g., "200ml", "Mint", "500mg"
    status: ProductStatus = ProductStatus.ACTIVE
    packaging_configs: list[PackagingConfig] = field(default_factory=list)

    def is_active(self) -> bool:
        return self.status == ProductStatus.ACTIVE

    def add_packaging(self, config: PackagingConfig) -> None:
        self.packaging_configs.append(config)

    def packaging_levels(self) -> list[PackagingLevel]:
        return [p.level for p in self.packaging_configs]


@dataclass
class ProductRecord:
    product_id: str
    product_name: str
    brand: str
    category: str
    sub_category: str
    source_system: str
    status: ProductStatus = ProductStatus.ACTIVE
    variants: list[ProductVariant] = field(default_factory=list)
    is_golden_record: bool = False
    duplicate_of: Optional[str] = None   # product_id of golden record if duplicate

    def is_active(self) -> bool:
        return self.status == ProductStatus.ACTIVE

    def is_duplicate(self) -> bool:
        return self.duplicate_of is not None

    def active_variant_count(self) -> int:
        return len([v for v in self.variants if v.is_active()])

    def add_variant(self, variant: ProductVariant) -> None:
        self.variants.append(variant)

    def full_hierarchy(self) -> str:
        return f"{self.category} > {self.sub_category} > {self.brand} > {self.product_name}"


@dataclass
class MatchResult:
    record_a_id: str
    record_b_id: str
    confidence: MatchConfidence
    match_score: float          # 0.0 - 1.0
    matched_fields: list[str] = field(default_factory=list)

    def is_likely_duplicate(self) -> bool:
        return self.confidence in (MatchConfidence.EXACT, MatchConfidence.HIGH)


class ProductMasterManager:
    def __init__(self):
        self._products: dict[str, ProductRecord] = {}

    def register(self, product: ProductRecord) -> None:
        self._products[product.product_id] = product

    def get(self, product_id: str) -> Optional[ProductRecord]:
        return self._products.get(product_id)

    def all_products(self) -> list[ProductRecord]:
        return list(self._products.values())

    def golden_records(self) -> list[ProductRecord]:
        return [p for p in self._products.values() if p.is_golden_record]

    def duplicates(self) -> list[ProductRecord]:
        return [p for p in self._products.values() if p.is_duplicate()]

    def active_products(self) -> list[ProductRecord]:
        return [p for p in self._products.values() if p.is_active()]

    def by_category(self, category: str) -> list[ProductRecord]:
        return [p for p in self._products.values() if p.category == category]

    def by_brand(self, brand: str) -> list[ProductRecord]:
        return [p for p in self._products.values() if p.brand == brand]

    def by_source_system(self, source: str) -> list[ProductRecord]:
        return [p for p in self._products.values() if p.source_system == source]

    def mark_as_duplicate(self, product_id: str, golden_record_id: str) -> bool:
        product = self._products.get(product_id)
        if product is None or product_id == golden_record_id:
            return False
        product.duplicate_of = golden_record_id
        return True

    def promote_to_golden(self, product_id: str) -> bool:
        product = self._products.get(product_id)
        if product is None:
            return False
        product.is_golden_record = True
        return True

    def find_potential_duplicates(self, threshold_score: float = 0.9) -> list[MatchResult]:
        """Simple name-based duplicate detection for demonstration."""
        results = []
        products = list(self._products.values())
        for i, a in enumerate(products):
            for b in products[i + 1:]:
                if a.brand == b.brand and a.category == b.category:
                    name_a = a.product_name.lower()
                    name_b = b.product_name.lower()
                    if name_a == name_b:
                        results.append(MatchResult(a.product_id, b.product_id,
                                                    MatchConfidence.EXACT, 1.0,
                                                    ["product_name", "brand", "category"]))
        return results

    def summary(self) -> dict:
        return {
            "total_products": len(self._products),
            "active": len(self.active_products()),
            "golden_records": len(self.golden_records()),
            "duplicates": len(self.duplicates()),
            "total_variants": sum(len(p.variants) for p in self._products.values()),
        }
