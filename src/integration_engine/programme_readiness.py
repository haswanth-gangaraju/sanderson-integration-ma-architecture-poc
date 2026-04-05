"""
Programme Readiness Assessment — gate-based readiness scoring for M&A integration workstreams.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List


class ReadinessGate(Enum):
    NETWORK_CONNECTIVITY  = "NETWORK_CONNECTIVITY"
    IDENTITY_FEDERATION   = "IDENTITY_FEDERATION"
    API_CONTRACTS         = "API_CONTRACTS"
    MASTER_DATA_OWNERSHIP = "MASTER_DATA_OWNERSHIP"
    DATA_MIGRATION_PLAN   = "DATA_MIGRATION_PLAN"
    TESTING_SIGN_OFF      = "TESTING_SIGN_OFF"
    CUTOVER_RUNBOOK       = "CUTOVER_RUNBOOK"


class GateResult(Enum):
    PASS  = "PASS"
    FAIL  = "FAIL"
    AMBER = "AMBER"


@dataclass
class GateAssessment:
    gate: ReadinessGate
    result: GateResult
    score: int    # 0-100
    notes: str = ""


@dataclass
class ReadinessReport:
    programme_name: str
    gates: List[GateAssessment]
    overall_score: int
    go_live_recommendation: str

    @property
    def passed_gates(self) -> int:
        return sum(1 for g in self.gates if g.result == GateResult.PASS)

    @property
    def failed_gates(self) -> int:
        return sum(1 for g in self.gates if g.result == GateResult.FAIL)

    def summary(self) -> str:
        lines = [
            f"=== PROGRAMME READINESS: {self.programme_name} ===",
            f"Overall score: {self.overall_score}/100",
            f"Gates passed: {self.passed_gates}/{len(self.gates)}",
            f"Recommendation: {self.go_live_recommendation}",
            "",
        ]
        for g in self.gates:
            lines.append(f"  [{g.result.value:5s}] {g.gate.value} — score: {g.score}/100")
            if g.notes:
                lines.append(f"         {g.notes}")
        return "\n".join(lines)


class ProgrammeReadinessAssessor:
    """Assesses integration programme readiness using gate-based scoring."""

    GATE_WEIGHTS: Dict[ReadinessGate, float] = {
        ReadinessGate.NETWORK_CONNECTIVITY:  0.10,
        ReadinessGate.IDENTITY_FEDERATION:   0.10,
        ReadinessGate.API_CONTRACTS:         0.20,
        ReadinessGate.MASTER_DATA_OWNERSHIP: 0.20,
        ReadinessGate.DATA_MIGRATION_PLAN:   0.20,
        ReadinessGate.TESTING_SIGN_OFF:      0.10,
        ReadinessGate.CUTOVER_RUNBOOK:       0.10,
    }

    def assess(
        self,
        programme_name: str,
        gate_scores: Dict[ReadinessGate, int],
    ) -> ReadinessReport:
        """
        Assess readiness given a dict of gate_name -> score (0-100).
        Missing gates are treated as score=0.
        """
        assessments: List[GateAssessment] = []

        for gate in ReadinessGate:
            score = gate_scores.get(gate, 0)
            score = max(0, min(100, score))

            if score >= 80:
                result = GateResult.PASS
                notes = "Satisfactory"
            elif score >= 50:
                result = GateResult.AMBER
                notes = "Requires attention before go-live"
            else:
                result = GateResult.FAIL
                notes = "Blocking — must resolve before programme can proceed"

            assessments.append(GateAssessment(
                gate=gate, result=result, score=score, notes=notes
            ))

        # Weighted overall score
        overall = sum(
            a.score * self.GATE_WEIGHTS.get(a.gate, 0.0)
            for a in assessments
        )
        overall = int(round(overall))

        # Recommendation
        failed_count = sum(1 for a in assessments if a.result == GateResult.FAIL)
        if failed_count > 0:
            recommendation = f"NOT READY — {failed_count} gate(s) failing. Resolve before go-live."
        elif overall >= 80:
            recommendation = "READY — all gates passing, proceed to go-live planning."
        else:
            recommendation = "AMBER — address amber gates before scheduling go-live."

        return ReadinessReport(
            programme_name=programme_name,
            gates=assessments,
            overall_score=overall,
            go_live_recommendation=recommendation,
        )
