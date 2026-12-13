"""Registry of active compliance evaluation engines covering all statutory DPDP categories."""
from typing import List
from app.compliance.base import ComplianceEngine
from app.compliance.notice import NoticeAnalyzer
from app.compliance.consent import ConsentEngine
from app.compliance.purpose import PurposeEngine
from app.compliance.minimisation import DataMinimisationAnalyzer
from app.compliance.retention import RetentionEngine
from app.compliance.rights import DataPrincipalRightsAnalyzer
from app.compliance.grievance import GrievanceAnalyzer
from app.compliance.governance_security import (
    SecuritySafeguardsAssessment,
    BreachReadinessAssessment,
    ChildrenDataAssessment,
    ProcessorGovernanceAssessment,
    SignificantDataFiduciaryAssessment,
    OrganisationalGovernanceAssessment,
)


class ComplianceRegistry:
    """Manages active compliance engines for the DPDP Self-Check pipeline."""

    @staticmethod
    def get_active_engines() -> List[ComplianceEngine]:
        """Returns all 13 statutory DPDP compliance evaluation engines."""
        return [
            NoticeAnalyzer(),
            ConsentEngine(),
            PurposeEngine(),
            DataMinimisationAnalyzer(),
            RetentionEngine(),
            DataPrincipalRightsAnalyzer(),
            GrievanceAnalyzer(),
            SecuritySafeguardsAssessment(),
            BreachReadinessAssessment(),
            ChildrenDataAssessment(),
            ProcessorGovernanceAssessment(),
            SignificantDataFiduciaryAssessment(),
            OrganisationalGovernanceAssessment(),
        ]
