"""
API Contract Validator — validates REST/event-driven API contracts between integrated systems.
Simulates iPaaS (Boomi/Snaplogic-equivalent) contract enforcement for M&A integration programmes.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional


class ContractStatus(Enum):
    VALID = "VALID"
    INVALID = "INVALID"
    WARNING = "WARNING"


class IntegrationPattern(Enum):
    REST = "REST"
    EVENT_DRIVEN = "EVENT_DRIVEN"
    BATCH = "BATCH"
    REAL_TIME = "REAL_TIME"


@dataclass
class ApiEndpoint:
    name: str
    method: str          # GET, POST, PUT, DELETE, EVENT
    path: str
    required_fields: List[str]
    optional_fields: List[str] = field(default_factory=list)
    pattern: IntegrationPattern = IntegrationPattern.REST
    auth_required: bool = True


@dataclass
class ContractViolation:
    endpoint: str
    violation_type: str
    message: str
    severity: str  # ERROR, WARNING


@dataclass
class ContractValidationResult:
    system_name: str
    status: ContractStatus
    endpoints_checked: int
    violations: List[ContractViolation] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return self.status == ContractStatus.VALID

    @property
    def error_count(self) -> int:
        return sum(1 for v in self.violations if v.severity == "ERROR")


class ApiContractValidator:
    """
    Validates API contracts for M&A system integrations.
    Enforces field presence, method correctness, auth requirements, and pattern compliance.
    """

    VALID_HTTP_METHODS = {"GET", "POST", "PUT", "DELETE", "PATCH", "EVENT", "STREAM"}

    def __init__(self) -> None:
        self._system_contracts: Dict[str, List[ApiEndpoint]] = {}

    def register_system(self, system_name: str, endpoints: List[ApiEndpoint]) -> None:
        """Register a system's API contract."""
        if not system_name:
            raise ValueError("system_name must not be empty")
        if not endpoints:
            raise ValueError(f"No endpoints registered for {system_name}")
        self._system_contracts[system_name] = endpoints

    def validate_payload(
        self,
        system_name: str,
        endpoint_name: str,
        payload: Dict,
    ) -> ContractValidationResult:
        """Validate a payload against the registered contract for a given endpoint."""
        if system_name not in self._system_contracts:
            return ContractValidationResult(
                system_name=system_name,
                status=ContractStatus.INVALID,
                endpoints_checked=0,
                violations=[ContractViolation(
                    endpoint=endpoint_name,
                    violation_type="SYSTEM_NOT_REGISTERED",
                    message=f"System '{system_name}' has no registered contract",
                    severity="ERROR",
                )],
            )

        endpoint = next(
            (e for e in self._system_contracts[system_name] if e.name == endpoint_name),
            None,
        )
        if endpoint is None:
            return ContractValidationResult(
                system_name=system_name,
                status=ContractStatus.INVALID,
                endpoints_checked=1,
                violations=[ContractViolation(
                    endpoint=endpoint_name,
                    violation_type="ENDPOINT_NOT_FOUND",
                    message=f"Endpoint '{endpoint_name}' not found in contract for '{system_name}'",
                    severity="ERROR",
                )],
            )

        violations: List[ContractViolation] = []
        warnings: List[str] = []

        # Check required fields
        for req_field in endpoint.required_fields:
            if req_field not in payload:
                violations.append(ContractViolation(
                    endpoint=endpoint_name,
                    violation_type="MISSING_REQUIRED_FIELD",
                    message=f"Required field '{req_field}' missing from payload",
                    severity="ERROR",
                ))

        # Check for unexpected fields (warning only)
        known_fields = set(endpoint.required_fields) | set(endpoint.optional_fields)
        for key in payload:
            if key not in known_fields:
                warnings.append(f"Unexpected field '{key}' not in contract for '{endpoint_name}'")

        # Auth check
        if endpoint.auth_required and "Authorization" not in payload and "auth_token" not in payload:
            violations.append(ContractViolation(
                endpoint=endpoint_name,
                violation_type="MISSING_AUTH",
                message=f"Endpoint '{endpoint_name}' requires authentication but no auth field found",
                severity="ERROR",
            ))

        status = ContractStatus.VALID if not violations else ContractStatus.INVALID
        if not violations and warnings:
            status = ContractStatus.WARNING

        return ContractValidationResult(
            system_name=system_name,
            status=status,
            endpoints_checked=1,
            violations=violations,
            warnings=warnings,
        )

    def validate_system_contract(self, system_name: str) -> ContractValidationResult:
        """Validate the structural integrity of a system's contract definition."""
        if system_name not in self._system_contracts:
            return ContractValidationResult(
                system_name=system_name,
                status=ContractStatus.INVALID,
                endpoints_checked=0,
                violations=[ContractViolation(
                    endpoint="*",
                    violation_type="SYSTEM_NOT_REGISTERED",
                    message=f"System '{system_name}' not registered",
                    severity="ERROR",
                )],
            )

        endpoints = self._system_contracts[system_name]
        violations: List[ContractViolation] = []

        for ep in endpoints:
            if ep.method not in self.VALID_HTTP_METHODS:
                violations.append(ContractViolation(
                    endpoint=ep.name,
                    violation_type="INVALID_METHOD",
                    message=f"Method '{ep.method}' is not a valid HTTP/event method",
                    severity="ERROR",
                ))
            if not ep.path.startswith("/") and ep.pattern == IntegrationPattern.REST:
                violations.append(ContractViolation(
                    endpoint=ep.name,
                    violation_type="INVALID_PATH",
                    message=f"REST endpoint path must start with '/' — got '{ep.path}'",
                    severity="ERROR",
                ))
            if not ep.required_fields and ep.method in {"POST", "PUT", "PATCH"}:
                violations.append(ContractViolation(
                    endpoint=ep.name,
                    violation_type="NO_REQUIRED_FIELDS",
                    message=f"Mutating endpoint '{ep.name}' has no required fields defined",
                    severity="WARNING",
                ))

        status = ContractStatus.VALID if not violations else ContractStatus.INVALID
        return ContractValidationResult(
            system_name=system_name,
            status=status,
            endpoints_checked=len(endpoints),
            violations=violations,
        )

    def list_registered_systems(self) -> List[str]:
        return list(self._system_contracts.keys())
