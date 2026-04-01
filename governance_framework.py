"""
Governance Framework — models enterprise data governance:
data ownership model, policy enforcement, business glossary,
metadata lineage, and DAMA-DMBOK aligned domain governance.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class DataDomain(Enum):
    PRODUCT = "PRODUCT"
    SUPPLIER = "SUPPLIER"
    CUSTOMER = "CUSTOMER"
    LOCATION = "LOCATION"
    FINANCE = "FINANCE"


class StewardshipRole(Enum):
    DATA_OWNER = "DATA_OWNER"             # Accountable — business sign-off
    DATA_STEWARD = "DATA_STEWARD"         # Responsible — day-to-day quality
    DATA_CUSTODIAN = "DATA_CUSTODIAN"     # Technical — platform management
    DATA_CONSUMER = "DATA_CONSUMER"       # Read-only — analytical use


class PolicyStatus(Enum):
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    UNDER_REVIEW = "UNDER_REVIEW"
    RETIRED = "RETIRED"


class ClassificationLevel(Enum):
    PUBLIC = "PUBLIC"
    INTERNAL = "INTERNAL"
    CONFIDENTIAL = "CONFIDENTIAL"
    RESTRICTED = "RESTRICTED"


@dataclass
class GlossaryTerm:
    term_id: str
    term_name: str
    domain: DataDomain
    definition: str
    synonyms: list[str] = field(default_factory=list)
    related_terms: list[str] = field(default_factory=list)
    owner: str = ""

    def has_synonym(self, word: str) -> bool:
        return word.lower() in [s.lower() for s in self.synonyms]


@dataclass
class DataOwnership:
    entity_name: str
    domain: DataDomain
    owner_name: str
    owner_role: StewardshipRole
    steward_name: str = ""
    classification: ClassificationLevel = ClassificationLevel.INTERNAL

    def has_steward(self) -> bool:
        return bool(self.steward_name)

    def is_confidential_or_above(self) -> bool:
        return self.classification in (ClassificationLevel.CONFIDENTIAL, ClassificationLevel.RESTRICTED)


@dataclass
class DataPolicy:
    policy_id: str
    policy_name: str
    domain: DataDomain
    description: str
    status: PolicyStatus = PolicyStatus.DRAFT
    enforced_entities: list[str] = field(default_factory=list)

    def is_active(self) -> bool:
        return self.status == PolicyStatus.ACTIVE

    def applies_to(self, entity_name: str) -> bool:
        return entity_name in self.enforced_entities

    def entity_count(self) -> int:
        return len(self.enforced_entities)


@dataclass
class LineageNode:
    node_id: str
    system_name: str
    entity_name: str
    is_source: bool = False
    is_target: bool = False
    upstream_nodes: list[str] = field(default_factory=list)   # node_ids

    def has_upstream(self) -> bool:
        return len(self.upstream_nodes) > 0


class GovernanceFramework:
    def __init__(self, programme_name: str):
        self.programme_name = programme_name
        self._glossary: dict[str, GlossaryTerm] = {}
        self._ownership: dict[str, DataOwnership] = {}
        self._policies: dict[str, DataPolicy] = {}
        self._lineage: dict[str, LineageNode] = {}

    # --- Glossary ---
    def add_term(self, term: GlossaryTerm) -> None:
        self._glossary[term.term_id] = term

    def get_term(self, term_id: str) -> Optional[GlossaryTerm]:
        return self._glossary.get(term_id)

    def terms_by_domain(self, domain: DataDomain) -> list[GlossaryTerm]:
        return [t for t in self._glossary.values() if t.domain == domain]

    # --- Ownership ---
    def register_ownership(self, ownership: DataOwnership) -> None:
        self._ownership[ownership.entity_name] = ownership

    def get_ownership(self, entity_name: str) -> Optional[DataOwnership]:
        return self._ownership.get(entity_name)

    def entities_by_domain(self, domain: DataDomain) -> list[DataOwnership]:
        return [o for o in self._ownership.values() if o.domain == domain]

    def entities_without_steward(self) -> list[DataOwnership]:
        return [o for o in self._ownership.values() if not o.has_steward()]

    def restricted_entities(self) -> list[DataOwnership]:
        return [o for o in self._ownership.values() if o.classification == ClassificationLevel.RESTRICTED]

    # --- Policies ---
    def register_policy(self, policy: DataPolicy) -> None:
        self._policies[policy.policy_id] = policy

    def get_policy(self, policy_id: str) -> Optional[DataPolicy]:
        return self._policies.get(policy_id)

    def active_policies(self) -> list[DataPolicy]:
        return [p for p in self._policies.values() if p.is_active()]

    def policies_for_entity(self, entity_name: str) -> list[DataPolicy]:
        return [p for p in self._policies.values() if p.applies_to(entity_name)]

    # --- Lineage ---
    def register_node(self, node: LineageNode) -> None:
        self._lineage[node.node_id] = node

    def get_node(self, node_id: str) -> Optional[LineageNode]:
        return self._lineage.get(node_id)

    def source_nodes(self) -> list[LineageNode]:
        return [n for n in self._lineage.values() if n.is_source]

    def target_nodes(self) -> list[LineageNode]:
        return [n for n in self._lineage.values() if n.is_target]

    def upstream_nodes_for(self, node_id: str) -> list[LineageNode]:
        node = self._lineage.get(node_id)
        if not node:
            return []
        return [self._lineage[uid] for uid in node.upstream_nodes if uid in self._lineage]

    # --- Summary ---
    def governance_summary(self) -> dict:
        return {
            "programme": self.programme_name,
            "glossary_terms": len(self._glossary),
            "owned_entities": len(self._ownership),
            "entities_without_steward": len(self.entities_without_steward()),
            "active_policies": len(self.active_policies()),
            "total_policies": len(self._policies),
            "lineage_nodes": len(self._lineage),
            "restricted_entities": len(self.restricted_entities()),
        }
