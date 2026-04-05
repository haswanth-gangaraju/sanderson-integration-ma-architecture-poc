"""
Blueprint Generator — produces Integration Playbooks and Architecture Blueprint reports.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional
import datetime


@dataclass
class IntegrationBlueprintInput:
    programme_name: str
    acquiring_company: str
    target_company: str
    workstreams: List[str]
    api_systems: List[str]
    master_data_domains: List[str]
    integration_patterns: List[str]
    target_go_live: str


@dataclass
class BlueprintSection:
    title: str
    content: List[str]


@dataclass
class IntegrationBlueprint:
    programme_name: str
    generated_at: str
    sections: List[BlueprintSection] = field(default_factory=list)
    readiness_score: int = 0

    def to_text(self) -> str:
        lines = [
            "=" * 60,
            f"INTEGRATION ARCHITECTURE BLUEPRINT",
            f"Programme: {self.programme_name}",
            f"Generated: {self.generated_at}",
            f"Readiness Score: {self.readiness_score}/100",
            "=" * 60,
        ]
        for section in self.sections:
            lines.append(f"\n### {section.title} ###")
            for item in section.content:
                lines.append(f"  - {item}")
        return "\n".join(lines)


class BlueprintGenerator:
    """Generates Integration Playbooks and Architecture Blueprint documents."""

    def generate_blueprint(self, inp: IntegrationBlueprintInput) -> IntegrationBlueprint:
        """Generate a full Integration Architecture Blueprint."""
        sections: List[BlueprintSection] = []

        # Programme Overview
        sections.append(BlueprintSection(
            title="Programme Overview",
            content=[
                f"Acquiring company: {inp.acquiring_company}",
                f"Target company: {inp.target_company}",
                f"Target go-live: {inp.target_go_live}",
                f"Total integration workstreams: {len(inp.workstreams)}",
            ],
        ))

        # Workstream Summary
        sections.append(BlueprintSection(
            title="Integration Workstreams",
            content=[f"Workstream: {ws}" for ws in inp.workstreams],
        ))

        # API Architecture
        sections.append(BlueprintSection(
            title="API Architecture",
            content=[
                f"System: {sys}" for sys in inp.api_systems
            ] + [f"Pattern: {p}" for p in inp.integration_patterns],
        ))

        # Master Data Governance
        sections.append(BlueprintSection(
            title="Master Data Domains",
            content=[f"Domain: {d}" for d in inp.master_data_domains],
        ))

        # Integration Playbook
        sections.append(BlueprintSection(
            title="Integration Playbook",
            content=[
                "Phase 1: Foundation — network connectivity, security zones, identity federation",
                "Phase 2: Core systems — ERP integration (Finance, GL, AP/AR)",
                "Phase 3: CRM and customer data alignment",
                "Phase 4: HR and employee master data merge",
                "Phase 5: Operational systems and reporting cutover",
            ],
        ))

        # Governance Framework
        sections.append(BlueprintSection(
            title="Architecture Governance Framework",
            content=[
                "Architecture review board: weekly during integration",
                "API contract freeze: 30 days before go-live",
                "Master data ownership: locked at Phase 1 completion",
                "Change management: all interface changes require CAB approval",
                "Rollback criteria: >5% data reconciliation failures trigger pause",
            ],
        ))

        # Compute readiness score
        score = 60  # base
        score += min(10, len(inp.workstreams) * 2)
        score += min(10, len(inp.api_systems) * 2)
        score += min(10, len(inp.master_data_domains) * 2)
        score += 10 if inp.target_go_live else 0
        score = min(100, score)

        return IntegrationBlueprint(
            programme_name=inp.programme_name,
            generated_at=datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
            sections=sections,
            readiness_score=score,
        )

    def generate_playbook_summary(self, programme_name: str, workstreams: List[str]) -> str:
        """Generate a concise integration playbook summary."""
        lines = [
            f"INTEGRATION PLAYBOOK — {programme_name}",
            f"Workstreams ({len(workstreams)}):",
        ]
        for i, ws in enumerate(workstreams, 1):
            lines.append(f"  {i}. {ws}")
        lines += [
            "",
            "Standard sequencing:",
            "  1. Network & Identity (no dependencies)",
            "  2. ERP Finance (depends on: Network)",
            "  3. CRM (depends on: Network, ERP Finance for customer master)",
            "  4. HR Systems (depends on: Network)",
            "  5. Reporting & BI (depends on: all core systems)",
        ]
        return "\n".join(lines)
