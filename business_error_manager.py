#!/usr/bin/env python3
"""
Business Error Manager
Detects, logs, and corrects business logic errors in SQL queries and results
Generates error reports with recommendations
"""

import json
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("BusinessErrorManager")

# ============================================================================
# ERROR TYPES & SEVERITY
# ============================================================================

class ErrorType(Enum):
    """Business error types"""
    DEFINITION_MISMATCH = "DEFINITION_MISMATCH"
    MISSING_DIMENSION = "MISSING_DIMENSION"
    WRONG_AGGREGATION = "WRONG_AGGREGATION"
    INVALID_STATUS = "INVALID_STATUS"
    DATE_INCONSISTENCY = "DATE_INCONSISTENCY"
    FORMULA_DEVIATION = "FORMULA_DEVIATION"
    DATA_QUALITY = "DATA_QUALITY"
    SECURITY_VIOLATION = "SECURITY_VIOLATION"
    PERFORMANCE_ISSUE = "PERFORMANCE_ISSUE"
    UNKNOWN = "UNKNOWN"

class SeverityLevel(Enum):
    """Error severity levels"""
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"

# ============================================================================
# DATA STRUCTURES
# ============================================================================

@dataclass
class BusinessError:
    """Represents a detected business error"""
    error_type: ErrorType
    severity: SeverityLevel
    title: str
    description: str
    affected_query: str
    affected_field: str
    expected_value: Optional[str]
    actual_value: Optional[str]
    kpi_term: Optional[str]
    recommendation: str
    correction_sql: Optional[str]
    detected_at: str
    corrected: bool = False
    correction_applied_at: Optional[str] = None
    notes: str = ""
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return asdict(self)


@dataclass
class ErrorStatistics:
    """Error statistics"""
    total_errors: int
    by_type: Dict[str, int]
    by_severity: Dict[str, int]
    corrected_count: int
    critical_count: int
    open_count: int
    correction_rate: float
    last_update: str


# ============================================================================
# BUSINESS ERROR RULES
# ============================================================================

BUSINESS_RULES = {
    # Acceptance Rate Rules
    "acceptance_rate": {
        "formula": "ACCEPTED / TOTAL * 100",
        "valid_range": (0, 100),
        "required_fields": ["status", "application_date_id"],
        "valid_statuses": ["applied", "interview", "accepted", "rejected", "withdrawn"],
    },
    
    # Recruitment Lead Time Rules
    "recruitment_lead_time": {
        "formula": "AVG(DECISION_DATE - APPLICATION_DATE)",
        "valid_range": (0, 365),  # days
        "required_fields": ["application_date_id", "decision_date_id"],
        "notes": "Negative delays indicate data quality issues",
    },
    
    # CV Match Score Rules
    "cv_match_score": {
        "formula": "MATCHING_SKILLS / REQUIRED_SKILLS * 100",
        "valid_range": (0, 100),
        "required_fields": ["cv_match_score"],
        "notes": "Scores outside 0-100 violate business definition",
    },
    
    # Interview Feedback Score Rules
    "interviewer_feedback_score": {
        "formula": "Subjective rating",
        "valid_range": (0, 10),
        "required_fields": ["interviewer_feedback_score"],
    },
    
    # Candidature Status Rules
    "candidature_status": {
        "valid_values": ["applied", "interview", "accepted", "rejected", "withdrawn"],
        "workflow": "applied -> interview -> {accepted|rejected} or withdrawn",
    },
    
    # Interview Result Rules
    "interview_result": {
        "valid_values": ["passed", "failed", "pending"],
        "notes": "'passed' requires feedback_score >= 7",
    },
}

# Common business errors
KNOWN_ERRORS = {
    "ERROR_001": {
        "title": "Acceptance Rate > 100%",
        "description": "Calculated acceptance rate exceeds 100%",
        "type": ErrorType.FORMULA_DEVIATION,
        "severity": SeverityLevel.CRITICAL,
        "cause": "ACCEPTED count includes non-distinct records or duplicates",
        "fix": "Ensure COUNT(DISTINCT candidate_id) in denominator",
    },
    
    "ERROR_002": {
        "title": "Negative Recruitment Lead Time",
        "description": "Decision date is before application date",
        "type": ErrorType.DATE_INCONSISTENCY,
        "severity": SeverityLevel.ERROR,
        "cause": "Data quality issue or timezone mismatch",
        "fix": "Filter WHERE decision_date_id >= application_date_id",
    },
    
    "ERROR_003": {
        "title": "CV Match Score Out of Range",
        "description": "CV match score is outside 0-100 range",
        "type": ErrorType.DATA_QUALITY,
        "severity": SeverityLevel.ERROR,
        "cause": "Algorithm error or data corruption",
        "fix": "Validate and recalculate with BETWEEN 0 AND 100 constraint",
    },
    
    "ERROR_004": {
        "title": "Invalid Candidature Status",
        "description": "Status value not in allowed list",
        "type": ErrorType.INVALID_STATUS,
        "severity": SeverityLevel.ERROR,
        "cause": "Data entry error or missing status mapping",
        "fix": "Only allow: applied, interview, accepted, rejected, withdrawn",
    },
    
    "ERROR_005": {
        "title": "Missing Dimension Reference",
        "description": "Fact table row references non-existent dimension",
        "type": ErrorType.MISSING_DIMENSION,
        "severity": SeverityLevel.ERROR,
        "cause": "FK constraint violated or orphaned record",
        "fix": "Add LEFT JOIN with IS NULL check and fix references",
    },
    
    "ERROR_006": {
        "title": "Interview Result Inconsistent",
        "description": "Result='passed' but feedback_score < 7",
        "type": ErrorType.DEFINITION_MISMATCH,
        "severity": SeverityLevel.WARNING,
        "cause": "Business rule violation",
        "fix": "Ensure passed interviews have score >= 7",
    },
    
    "ERROR_007": {
        "title": "Active Candidate Not Updated",
        "description": "Active candidate has last interaction > 30 days ago",
        "type": ErrorType.DATA_QUALITY,
        "severity": SeverityLevel.WARNING,
        "cause": "Missing data or stale record",
        "fix": "Update last_interaction_date or mark as inactive",
    },
    
    "ERROR_008": {
        "title": "Query Performance Issue",
        "description": "Query returns more than row limit",
        "type": ErrorType.PERFORMANCE_ISSUE,
        "severity": SeverityLevel.WARNING,
        "cause": "Missing LIMIT or inefficient query",
        "fix": "Add LIMIT clause or create index",
    },
}


# ============================================================================
# BUSINESS ERROR MANAGER
# ============================================================================

class BusinessErrorManager:
    """Manages detection and correction of business errors"""
    
    def __init__(self):
        """Initialize error manager"""
        self.errors: List[BusinessError] = []
        self.error_log: List[Dict] = []
        self.corrections_applied = 0
        self.start_time = datetime.now()
    
    def detect_error(self,
                    error_type: ErrorType,
                    severity: SeverityLevel,
                    title: str,
                    description: str,
                    affected_query: str,
                    affected_field: str,
                    expected_value: Optional[str] = None,
                    actual_value: Optional[str] = None,
                    kpi_term: Optional[str] = None,
                    recommendation: str = "",
                    correction_sql: Optional[str] = None,
                    notes: str = "") -> BusinessError:
        """
        Detect and record a business error
        
        Args:
            error_type: Type of error
            severity: Severity level
            title: Error title
            description: Detailed description
            affected_query: Query that triggered error
            affected_field: Field involved
            expected_value: Expected value
            actual_value: Actual value
            kpi_term: Associated KPI term
            recommendation: How to fix
            correction_sql: SQL to correct
            notes: Additional notes
        
        Returns:
            BusinessError object
        """
        error = BusinessError(
            error_type=error_type,
            severity=severity,
            title=title,
            description=description,
            affected_query=affected_query,
            affected_field=affected_field,
            expected_value=expected_value,
            actual_value=actual_value,
            kpi_term=kpi_term,
            recommendation=recommendation,
            correction_sql=correction_sql,
            detected_at=datetime.now().isoformat(),
            notes=notes
        )
        
        self.errors.append(error)
        self.error_log.append({
            'timestamp': datetime.now().isoformat(),
            'error_id': len(self.errors),
            'type': error_type.value,
            'severity': severity.value,
            'title': title,
        })
        
        logger.warning(f"[{error_type.value}] {title}: {description}")
        
        return error
    
    def validate_acceptance_rate(self, rate: float, kpi_term: str = "acceptance_rate") -> Optional[BusinessError]:
        """Validate acceptance rate value"""
        if not (0 <= rate <= 100):
            return self.detect_error(
                error_type=ErrorType.FORMULA_DEVIATION,
                severity=SeverityLevel.CRITICAL if rate > 100 else SeverityLevel.WARNING,
                title=f"{kpi_term}: Invalid Acceptance Rate",
                description=f"Acceptance rate {rate}% is outside valid range [0, 100]",
                affected_query="SELECT acceptance_rate FROM v_kpi_acceptance_rejection_rate",
                affected_field="acceptance_rate",
                expected_value="0-100",
                actual_value=str(rate),
                kpi_term=kpi_term,
                recommendation="Recount using DISTINCT candidate_id and verify formula",
                correction_sql="""
                    SELECT 
                        ROUND(COUNT(DISTINCT CASE WHEN status = 'accepted' THEN candidate_id END)::NUMERIC / 
                              COUNT(DISTINCT candidate_id)::NUMERIC * 100, 2) as acceptance_rate
                    FROM fact_candidature
                """
            )
        return None
    
    def validate_lead_time(self, days: float, kpi_term: str = "recruitment_lead_time") -> Optional[BusinessError]:
        """Validate recruitment lead time"""
        if days < 0:
            return self.detect_error(
                error_type=ErrorType.DATE_INCONSISTENCY,
                severity=SeverityLevel.ERROR,
                title=f"{kpi_term}: Negative Lead Time",
                description=f"Lead time {days} days is negative",
                affected_query="SELECT avg_recruitment_days FROM v_kpi_recruitment_lead_time",
                affected_field="recruitment_lead_time",
                expected_value="> 0 days",
                actual_value=str(days),
                kpi_term=kpi_term,
                recommendation="Add filter WHERE decision_date_id >= application_date_id",
                correction_sql="""
                    SELECT 
                        ROUND(AVG(
                            EXTRACT(DAY FROM (dd.date_key - ad.date_key))
                        ), 1) as avg_recruitment_days
                    FROM fact_candidature fc
                    LEFT JOIN dim_time ad ON fc.application_date_id = ad.date_key
                    LEFT JOIN dim_time dd ON fc.decision_date_id = dd.date_key
                    WHERE dd.date_key >= ad.date_key
                """
            )
        
        if days > 365:
            return self.detect_error(
                error_type=ErrorType.FORMULA_DEVIATION,
                severity=SeverityLevel.WARNING,
                title=f"{kpi_term}: Unusually Long Lead Time",
                description=f"Average lead time {days} days exceeds 1 year",
                affected_query="SELECT avg_recruitment_days FROM v_kpi_recruitment_lead_time",
                affected_field="recruitment_lead_time",
                expected_value="< 365 days",
                actual_value=str(days),
                kpi_term=kpi_term,
                recommendation="Investigate outliers and verify date logic",
                notes="May indicate slow pipeline or data quality issues"
            )
        
        return None
    
    def validate_cv_match_score(self, score: float, kpi_term: str = "cv_match_score") -> Optional[BusinessError]:
        """Validate CV match score"""
        if not (0 <= score <= 100):
            return self.detect_error(
                error_type=ErrorType.DATA_QUALITY,
                severity=SeverityLevel.ERROR,
                title=f"{kpi_term}: Out of Range",
                description=f"CV match score {score} is outside [0, 100]",
                affected_query="SELECT cv_match_score FROM fact_candidature WHERE cv_match_score NOT BETWEEN 0 AND 100",
                affected_field="cv_match_score",
                expected_value="0-100",
                actual_value=str(score),
                kpi_term=kpi_term,
                recommendation="Recalculate using normalized scoring algorithm",
                correction_sql="""
                    UPDATE fact_candidature 
                    SET cv_match_score = CASE 
                        WHEN cv_match_score > 100 THEN 100
                        WHEN cv_match_score < 0 THEN 0
                        ELSE cv_match_score 
                    END
                    WHERE cv_match_score NOT BETWEEN 0 AND 100
                """
            )
        return None
    
    def validate_interview_score(self, score: float, kpi_term: str = "interviewer_feedback_score") -> Optional[BusinessError]:
        """Validate interview feedback score"""
        if not (0 <= score <= 10):
            return self.detect_error(
                error_type=ErrorType.DATA_QUALITY,
                severity=SeverityLevel.ERROR,
                title=f"{kpi_term}: Invalid Score",
                description=f"Interview score {score} is outside [0, 10]",
                affected_query="SELECT interviewer_feedback_score FROM fact_interview WHERE interviewer_feedback_score NOT BETWEEN 0 AND 10",
                affected_field="interviewer_feedback_score",
                expected_value="0-10",
                actual_value=str(score),
                kpi_term=kpi_term,
                recommendation="Review scoring guidelines and correct scores",
                correction_sql="""
                    SELECT * FROM fact_interview 
                    WHERE interviewer_feedback_score NOT BETWEEN 0 AND 10 OR interviewer_feedback_score IS NULL
                """
            )
        return None
    
    def validate_candidature_status(self, status: str, kpi_term: str = "candidature_status") -> Optional[BusinessError]:
        """Validate candidature status"""
        valid_statuses = ["applied", "interview", "accepted", "rejected", "withdrawn"]
        if status not in valid_statuses:
            return self.detect_error(
                error_type=ErrorType.INVALID_STATUS,
                severity=SeverityLevel.ERROR,
                title=f"{kpi_term}: Invalid Status",
                description=f"Status '{status}' is not in valid list",
                affected_query=f"SELECT * FROM fact_candidature WHERE status = '{status}'",
                affected_field="status",
                expected_value=str(valid_statuses),
                actual_value=status,
                kpi_term=kpi_term,
                recommendation=f"Correct to one of: {', '.join(valid_statuses)}",
                correction_sql=f"""
                    SELECT DISTINCT status FROM fact_candidature 
                    WHERE status NOT IN ({','.join([repr(s) for s in valid_statuses])})
                """
            )
        return None
    
    def apply_correction(self, error: BusinessError, applied_correction: str) -> None:
        """Record that a correction was applied"""
        error.corrected = True
        error.correction_applied_at = datetime.now().isoformat()
        error.notes = applied_correction
        self.corrections_applied += 1
        
        logger.info(f"✅ Correction applied to error: {error.title}")
    
    def get_statistics(self) -> ErrorStatistics:
        """Get error statistics"""
        by_type = {}
        by_severity = {}
        
        for error in self.errors:
            # Count by type
            type_key = error.error_type.value
            by_type[type_key] = by_type.get(type_key, 0) + 1
            
            # Count by severity
            sev_key = error.severity.value
            by_severity[sev_key] = by_severity.get(sev_key, 0) + 1
        
        corrected_count = sum(1 for e in self.errors if e.corrected)
        critical_count = by_severity.get(SeverityLevel.CRITICAL.value, 0)
        open_count = len(self.errors) - corrected_count
        
        correction_rate = (corrected_count / len(self.errors) * 100) if self.errors else 0
        
        return ErrorStatistics(
            total_errors=len(self.errors),
            by_type=by_type,
            by_severity=by_severity,
            corrected_count=corrected_count,
            critical_count=critical_count,
            open_count=open_count,
            correction_rate=round(correction_rate, 1),
            last_update=datetime.now().isoformat()
        )
    
    def generate_report(self) -> Dict:
        """Generate comprehensive error report"""
        stats = self.get_statistics()
        
        # Group errors
        by_type = {}
        for error in self.errors:
            type_key = error.error_type.value
            if type_key not in by_type:
                by_type[type_key] = []
            by_type[type_key].append(error.to_dict())
        
        report = {
            "generation_time": datetime.now().isoformat(),
            "duration_minutes": round((datetime.now() - self.start_time).total_seconds() / 60, 2),
            "summary": {
                "total_errors": stats.total_errors,
                "corrected": stats.corrected_count,
                "open": stats.open_count,
                "correction_rate": f"{stats.correction_rate}%",
                "critical_count": stats.critical_count,
            },
            "by_type": stats.by_type,
            "by_severity": stats.by_severity,
            "errors_grouped": by_type,
            "recommendations": self._generate_recommendations(),
        }
        
        return report
    
    def _generate_recommendations(self) -> List[str]:
        """Generate recommendations based on errors"""
        recommendations = []
        
        stats = self.get_statistics()
        
        if stats.critical_count > 0:
            recommendations.append("🚨 CRITICAL: Address critical errors immediately")
        
        if stats.by_type.get(ErrorType.DATA_QUALITY.value, 0) > 3:
            recommendations.append("📋 Review data quality - multiple data issues detected")
        
        if stats.by_type.get(ErrorType.DATE_INCONSISTENCY.value, 0) > 0:
            recommendations.append("📅 Audit date fields and timezone handling")
        
        if stats.by_type.get(ErrorType.FORMULA_DEVIATION.value, 0) > 0:
            recommendations.append("⚙️ Verify KPI formulas against glossary definitions")
        
        if stats.by_type.get(ErrorType.SECURITY_VIOLATION.value, 0) > 0:
            recommendations.append("🔒 Review security policies and access controls")
        
        if stats.correction_rate < 50 and stats.open_count > 0:
            recommendations.append("⚠️  Many errors remain uncorrected - prioritize resolution")
        
        return recommendations


# ============================================================================
# DEMO & TESTING
# ============================================================================

def demo():
    """Demo the error manager"""
    print("🔍 Business Error Manager Demo\n")
    
    manager = BusinessErrorManager()
    
    # Simulate errors
    print("Detecting errors...\n")
    
    # Error 1: Acceptance rate > 100%
    manager.validate_acceptance_rate(105.5, "acceptance_rate")
    
    # Error 2: Negative lead time
    manager.validate_lead_time(-5, "recruitment_lead_time")
    
    # Error 3: Invalid CV score
    manager.validate_cv_match_score(150, "cv_match_score")
    
    # Error 4: Invalid status
    manager.validate_candidature_status("pending", "candidature_status")
    
    # Error 5: Invalid interview score
    manager.validate_interview_score(12.5, "interviewer_feedback_score")
    
    # Apply some corrections
    if manager.errors:
        manager.apply_correction(manager.errors[0], "Recalculated with DISTINCT candidate_id")
        manager.apply_correction(manager.errors[1], "Filtered WHERE decision_date >= application_date")
    
    # Generate report
    report = manager.generate_report()
    
    print("\n" + "="*80)
    print("ERROR REPORT")
    print("="*80)
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    demo()
