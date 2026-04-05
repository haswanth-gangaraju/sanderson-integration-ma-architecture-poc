"""
Master Data Governance — ownership rule enforcement and data consistency checks for M&A programmes.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional


class MasterDataDomain(Enum):
    FINANCE    = "FINANCE"
    CUSTOMER   = "CUSTOMER"
    EMPLOYEE   = "EMPLOYEE"
    PRODUCT    = "PRODUCT"
    SUPPLIER   = "SUPPLIER"
    LOCATION   = "LOCATION"


class GovernanceStatus(Enum):
    COMPLIANT     = "COMPLIANT"
    NON_COMPLIANT = "NON_COMPLIANT"
    REVIEW_NEEDED = "REVIEW_NEEDED"


@dataclass
class MasterDataRecord:
    domain: MasterDataDomain
    entity_id: str
    source_system: str
    owner_system: str
    fields: Dict[str, object]
    is_golden_record: bool = False


@dataclass
class GovernanceViolation:
    entity_id: str
    domain: str
    violation_type: str
    message: str
    severity: str  # CRITICAL, WARNING


@dataclass
class GovernanceCheckResult:
    domain: MasterDataDomain
    status: GovernanceStatus
    records_checked: int
    violations: List[GovernanceViolation] = field(default_factory=list)

    @property
    def is_compliant(self) -> bool:
        return self.status == GovernanceStatus.COMPLIANT

    @property
    def critical_count(self) -> int:
        return sum(1 for v in self.violations if v.severity == "CRITICAL")


class MasterDataGovernanceEngine:
    """
    Enforces master data ownership rules and consistency standards
    for M&A integration programmes.
    """

    # Required fields per domain
    DOMAIN_REQUIRED_FIELDS: Dict[MasterDataDomain, List[str]] = {
        MasterDataDomain.FINANCE:   ["gl_account", "cost_centre", "currency"],
        MasterDataDomain.CUSTOMER:  ["customer_id", "name", "country_code"],
        MasterDataDomain.EMPLOYEE:  ["employee_id", "name", "department"],
        MasterDataDomain.PRODUCT:   ["product_id", "sku", "category"],
        MasterDataDomain.SUPPLIER:  ["supplier_id", "name", "payment_terms"],
        MasterDataDomain.LOCATION:  ["location_id", "address", "country"],
    }

    def __init__(self) -> None:
        self._golden_records: Dict[str, MasterDataRecord] = {}
        self._ownership_rules: Dict[MasterDataDomain, str] = {}

    def set_ownership_rule(self, domain: MasterDataDomain, owner_system: str) -> None:
        """Define which system owns master data for a given domain."""
        if not owner_system:
            raise ValueError("owner_system must not be empty")
        self._ownership_rules[domain] = owner_system

    def register_golden_record(self, record: MasterDataRecord) -> None:
        """Register a master (golden) record."""
        self._golden_records[record.entity_id] = record

    def check_record_compliance(self, record: MasterDataRecord) -> GovernanceCheckResult:
        """Check a single record against governance rules."""
        violations: List[GovernanceViolation] = []

        # Ownership check
        expected_owner = self._ownership_rules.get(record.domain)
        if expected_owner and record.owner_system != expected_owner:
            violations.append(GovernanceViolation(
                entity_id=record.entity_id,
                domain=record.domain.value,
                violation_type="OWNERSHIP_VIOLATION",
                message=(
                    f"Record owned by '{record.owner_system}' but domain "
                    f"'{record.domain.value}' must be owned by '{expected_owner}'"
                ),
                severity="CRITICAL",
            ))

        # Required field check
        required = self.DOMAIN_REQUIRED_FIELDS.get(record.domain, [])
        for req_field in required:
            if req_field not in record.fields or record.fields[req_field] is None:
                violations.append(GovernanceViolation(
                    entity_id=record.entity_id,
                    domain=record.domain.value,
                    violation_type="MISSING_REQUIRED_FIELD",
                    message=f"Required field '{req_field}' missing or null for domain '{record.domain.value}'",
                    severity="CRITICAL",
                ))

        # Golden record conflict check
        if record.entity_id in self._golden_records and not record.is_golden_record:
            golden = self._golden_records[record.entity_id]
            if golden.source_system != record.source_system:
                violations.append(GovernanceViolation(
                    entity_id=record.entity_id,
                    domain=record.domain.value,
                    violation_type="GOLDEN_RECORD_CONFLICT",
                    message=(
                        f"Duplicate record from '{record.source_system}' conflicts "
                        f"with golden record from '{golden.source_system}'"
                    ),
                    severity="WARNING",
                ))

        if violations:
            critical = any(v.severity == "CRITICAL" for v in violations)
            status = GovernanceStatus.NON_COMPLIANT if critical else GovernanceStatus.REVIEW_NEEDED
        else:
            status = GovernanceStatus.COMPLIANT

        return GovernanceCheckResult(
            domain=record.domain,
            status=status,
            records_checked=1,
            violations=violations,
        )

    def check_domain_consistency(
        self, domain: MasterDataDomain, records: List[MasterDataRecord]
    ) -> GovernanceCheckResult:
        """Check consistency across all records in a domain."""
        all_violations: List[GovernanceViolation] = []
        for record in records:
            result = self.check_record_compliance(record)
            all_violations.extend(result.violations)

        critical_present = any(v.severity == "CRITICAL" for v in all_violations)
        if critical_present:
            status = GovernanceStatus.NON_COMPLIANT
        elif all_violations:
            status = GovernanceStatus.REVIEW_NEEDED
        else:
            status = GovernanceStatus.COMPLIANT

        return GovernanceCheckResult(
            domain=domain,
            status=status,
            records_checked=len(records),
            violations=all_violations,
        )

    def get_ownership_rules(self) -> Dict[str, str]:
        return {d.value: s for d, s in self._ownership_rules.items()}
