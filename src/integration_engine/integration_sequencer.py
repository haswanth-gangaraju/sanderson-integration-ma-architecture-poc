"""
Integration Sequencer — dependency-aware integration planning engine for M&A programmes.
Produces phased integration roadmaps respecting system dependencies.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Set


class WorkstreamStatus(Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETE = "COMPLETE"
    BLOCKED = "BLOCKED"


@dataclass
class IntegrationWorkstream:
    name: str
    system_type: str       # ERP, CRM, HR, FINANCE, OPERATIONAL
    dependencies: List[str] = field(default_factory=list)
    effort_days: int = 10
    parallel_eligible: bool = True


@dataclass
class IntegrationPhase:
    phase_number: int
    workstreams: List[str]
    total_effort_days: int
    parallel_count: int

    @property
    def description(self) -> str:
        return f"Phase {self.phase_number}: {', '.join(self.workstreams)}"


@dataclass
class SequencingResult:
    programme_name: str
    phases: List[IntegrationPhase]
    total_workstreams: int
    unresolvable_dependencies: List[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return len(self.unresolvable_dependencies) == 0

    @property
    def total_phases(self) -> int:
        return len(self.phases)

    def summary(self) -> str:
        lines = [
            f"Programme: {self.programme_name}",
            f"Total workstreams: {self.total_workstreams}",
            f"Integration phases: {self.total_phases}",
        ]
        for phase in self.phases:
            lines.append(f"  {phase.description} (effort: {phase.total_effort_days} days)")
        if self.unresolvable_dependencies:
            lines.append(f"BLOCKED: {self.unresolvable_dependencies}")
        return "\n".join(lines)


class IntegrationSequencer:
    """
    Produces dependency-aware integration sequencing for M&A workstreams.
    Uses topological sort to determine phasing order.
    """

    def __init__(self, programme_name: str) -> None:
        self.programme_name = programme_name
        self._workstreams: Dict[str, IntegrationWorkstream] = {}

    def add_workstream(self, workstream: IntegrationWorkstream) -> None:
        """Register a workstream with its dependencies."""
        self._workstreams[workstream.name] = workstream

    def sequence(self) -> SequencingResult:
        """Produce a phased integration plan respecting dependencies."""
        if not self._workstreams:
            return SequencingResult(
                programme_name=self.programme_name,
                phases=[],
                total_workstreams=0,
            )

        # Validate all dependencies exist
        unresolvable = []
        for ws in self._workstreams.values():
            for dep in ws.dependencies:
                if dep not in self._workstreams:
                    unresolvable.append(f"{ws.name} depends on unknown '{dep}'")

        if unresolvable:
            return SequencingResult(
                programme_name=self.programme_name,
                phases=[],
                total_workstreams=len(self._workstreams),
                unresolvable_dependencies=unresolvable,
            )

        # Kahn's topological sort for phase assignment
        in_degree: Dict[str, int] = {name: 0 for name in self._workstreams}
        for ws in self._workstreams.values():
            for dep in ws.dependencies:
                in_degree[ws.name] = in_degree.get(ws.name, 0) + 1

        # Recompute properly
        in_degree = {name: 0 for name in self._workstreams}
        for ws in self._workstreams.values():
            in_degree[ws.name] += len(ws.dependencies)

        phases: List[IntegrationPhase] = []
        completed: Set[str] = set()
        phase_num = 1

        while len(completed) < len(self._workstreams):
            # Find workstreams whose dependencies are all complete
            ready = [
                name for name, ws in self._workstreams.items()
                if name not in completed
                and all(dep in completed for dep in ws.dependencies)
            ]

            if not ready:
                # Cycle or error — mark remaining as blocked
                remaining = [n for n in self._workstreams if n not in completed]
                unresolvable.extend([f"Circular dependency involving: {remaining}"])
                break

            effort = max(
                self._workstreams[n].effort_days for n in ready
            )
            phases.append(IntegrationPhase(
                phase_number=phase_num,
                workstreams=sorted(ready),
                total_effort_days=effort,
                parallel_count=sum(
                    1 for n in ready if self._workstreams[n].parallel_eligible
                ),
            ))
            completed.update(ready)
            phase_num += 1

        return SequencingResult(
            programme_name=self.programme_name,
            phases=phases,
            total_workstreams=len(self._workstreams),
            unresolvable_dependencies=unresolvable,
        )

    def get_critical_path(self) -> List[str]:
        """Returns the workstream chain with longest total effort (critical path)."""
        result = self.sequence()
        if not result.is_valid or not result.phases:
            return []

        # Simple longest effort chain
        max_effort_per_phase = [
            max(
                self._workstreams[n].effort_days
                for n in phase.workstreams
            )
            for phase in result.phases
        ]
        # Return workstreams with max effort in each phase
        critical = []
        for phase in result.phases:
            max_e = max(self._workstreams[n].effort_days for n in phase.workstreams)
            for n in phase.workstreams:
                if self._workstreams[n].effort_days == max_e:
                    critical.append(n)
                    break
        return critical
