# mdm-data-governance-poc

A Python POC demonstrating enterprise Master Data Management and data governance engineering for a consumer healthcare/FMCG platform: product master data hierarchy and lifecycle, multi-dimension data quality rule execution, and DAMA-DMBOK aligned governance framework with policy enforcement and metadata lineage.

## Domain Coverage

| Module | Concepts Demonstrated |
|--------|-----------------------|
| `product_master_manager.py` | Product hierarchy taxonomy, variant/packaging lifecycle, golden record promotion, duplicate detection |
| `data_quality_engine.py` | 5-dimension quality KPIs, rule authoring, violation tracking, stewardship escalation |
| `governance_framework.py` | Data ownership model, policy enforcement, business glossary, metadata lineage |

## Key Features

- **Product Master Manager** — product hierarchy taxonomy (category/sub-category/brand/variant); packaging configuration management (UNIT/INNER/CASE/PALLET); golden record entity resolution; probabilistic duplicate detection; source system reconciliation
- **Data Quality Engine** — 5-dimension quality KPI scoring (Completeness, Accuracy, Consistency, Uniqueness, Timeliness); critical/major/minor rule severity; violation lifecycle (OPEN → IN_PROGRESS → RESOLVED); stewardship escalation (DATA_STEWARD → DATA_OWNER → GOVERNANCE_COUNCIL)
- **Governance Framework** — DAMA-DMBOK aligned data ownership matrices (owner/steward/custodian roles); policy lifecycle (DRAFT → ACTIVE → RETIRED); business glossary with synonym management; metadata lineage DAG (source → transformation → target)

## Tech Stack

- Python 3.11 — dataclasses, enums, type hints
- pytest — 90 unit tests, zero external dependencies

## Running Tests

```bash
python -m pytest tests/ -v --tb=short
```

## Project Structure

```
mdm-data-governance-poc/
├── product_master_manager.py    # Product MDM hierarchy and lifecycle
├── data_quality_engine.py       # Data quality rules and KPI tracking
├── governance_framework.py      # Governance policies, glossary, lineage
└── tests/
    ├── test_product_master_manager.py
    ├── test_data_quality_engine.py
    └── test_governance_framework.py
```
