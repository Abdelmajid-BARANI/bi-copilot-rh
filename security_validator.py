#!/usr/bin/env python3
"""
Security Validator for SQL Assistant
Prevents unauthorized operations (INSERT, DELETE, etc.)
Enforces access control and row limits for BI tables
"""

import re
import logging
from typing import Dict, Tuple, List, Optional
from dataclasses import dataclass
from enum import Enum

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("SecurityValidator")

# ============================================================================
# SECURITY CONFIGURATION
# ============================================================================

class OperationType(Enum):
    """SQL operation types"""
    SELECT = "SELECT"
    INSERT = "INSERT"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
    DROP = "DROP"
    ALTER = "ALTER"
    CREATE = "CREATE"
    TRUNCATE = "TRUNCATE"
    UNKNOWN = "UNKNOWN"

# Allowed tables for SELECT queries
ALLOWED_TABLES = {
    # BI Tables (Read-only)
    'dim_candidate': 'dimension',
    'dim_hr': 'dimension',
    'dim_job_offer': 'dimension',
    'dim_skill': 'dimension',
    'dim_time': 'dimension',
    'fact_candidature': 'fact',
    'fact_interview': 'fact',
    
    # KPI Views (Read-only)
    'v_kpi_acceptance_rejection_rate': 'view',
    'v_kpi_candidates_per_offer': 'view',
    'v_kpi_cv_by_domain_and_skill': 'view',
    'v_kpi_interviews_per_hr': 'view',
    'v_kpi_recruitment_lead_time': 'view',
    'v_kpi_top_skills_demanded': 'view',
}

# Forbidden tables (operational tables, never exposed)
FORBIDDEN_TABLES = {
    'account',
    'candidate',
    'hr',
    'admin',
    'joboffer',
    'jobofferapplication',
    'interview',
    'cv',
    'domain',
    'skill',
    'domainskill',
}

# Row limits per query type
ROW_LIMITS = {
    'SELECT': 50000,
    'SELECT_WITH_LIMIT': 10000,
    'SELECT_AGGREGATION': 10000,
}

# ============================================================================
# DATA STRUCTURES
# ============================================================================

@dataclass
class SecurityContext:
    """Security validation context"""
    query: str
    operation_type: OperationType
    tables_accessed: List[str]
    is_read_only: bool
    has_row_limit: bool
    row_limit: Optional[int]
    is_aggregation: bool
    violations: List[str]
    risk_level: str  # "SAFE", "WARNING", "BLOCKED"
    
    def is_valid(self) -> bool:
        """Check if query passes all security checks"""
        return self.risk_level != "BLOCKED"


# ============================================================================
# SECURITY VALIDATOR
# ============================================================================

class SecurityValidator:
    """Validates SQL queries for security compliance"""
    
    def __init__(self, 
                 allow_operational_tables: bool = False,
                 enforce_row_limit: bool = True,
                 max_row_limit: int = 50000):
        """
        Initialize Security Validator
        
        Args:
            allow_operational_tables: Allow access to operational tables
            enforce_row_limit: Enforce LIMIT clause
            max_row_limit: Maximum rows returned
        """
        self.allow_operational_tables = allow_operational_tables
        self.enforce_row_limit = enforce_row_limit
        self.max_row_limit = max_row_limit
        
        # Statistics
        self.total_validations = 0
        self.blocked_queries = 0
        self.warnings = 0
        self.safe_queries = 0
    
    def validate(self, query: str) -> SecurityContext:
        """
        Validate a SQL query
        
        Args:
            query: SQL query to validate
        
        Returns:
            SecurityContext with validation results
        """
        self.total_validations += 1
        
        context = SecurityContext(
            query=query,
            operation_type=self._detect_operation(query),
            tables_accessed=[],
            is_read_only=False,
            has_row_limit=False,
            row_limit=None,
            is_aggregation=False,
            violations=[],
            risk_level="SAFE"
        )
        
        # 1. Check operation type
        self._check_operation_type(context)
        if context.risk_level == "BLOCKED":
            self.blocked_queries += 1
            return context
        
        # 2. Extract tables
        context.tables_accessed = self._extract_tables(query)
        
        # 3. Check table access
        self._check_table_access(context)
        if context.risk_level == "BLOCKED":
            self.blocked_queries += 1
            return context
        
        # 4. Check aggregations
        context.is_aggregation = self._is_aggregation(query)
        
        # 5. Check row limits
        context.has_row_limit = self._has_limit_clause(query)
        context.row_limit = self._extract_limit_value(query)
        self._check_row_limit(context)
        
        # Update statistics
        if context.risk_level == "BLOCKED":
            self.blocked_queries += 1
        elif context.risk_level == "WARNING":
            self.warnings += 1
        else:
            self.safe_queries += 1
        
        return context
    
    def _detect_operation(self, query: str) -> OperationType:
        """Detect SQL operation type"""
        query_upper = query.strip().upper()
        
        if query_upper.startswith('SELECT'):
            return OperationType.SELECT
        elif query_upper.startswith('INSERT'):
            return OperationType.INSERT
        elif query_upper.startswith('UPDATE'):
            return OperationType.UPDATE
        elif query_upper.startswith('DELETE'):
            return OperationType.DELETE
        elif query_upper.startswith('DROP'):
            return OperationType.DROP
        elif query_upper.startswith('ALTER'):
            return OperationType.ALTER
        elif query_upper.startswith('CREATE'):
            return OperationType.CREATE
        elif query_upper.startswith('TRUNCATE'):
            return OperationType.TRUNCATE
        else:
            return OperationType.UNKNOWN
    
    def _check_operation_type(self, context: SecurityContext) -> None:
        """Check if operation type is allowed"""
        if context.operation_type in [
            OperationType.INSERT,
            OperationType.UPDATE,
            OperationType.DELETE,
            OperationType.DROP,
            OperationType.ALTER,
            OperationType.CREATE,
            OperationType.TRUNCATE
        ]:
            context.violations.append(
                f"❌ {context.operation_type.value} operations are FORBIDDEN"
            )
            context.risk_level = "BLOCKED"
        elif context.operation_type == OperationType.SELECT:
            context.is_read_only = True
        else:
            context.violations.append("❓ Unknown operation type")
            context.risk_level = "WARNING"
    
    def _extract_tables(self, query: str) -> List[str]:
        """Extract table names from query"""
        tables = []
        
        # Pattern for FROM/JOIN clauses
        from_pattern = r'\b(?:FROM|JOIN|INNER JOIN|LEFT JOIN|RIGHT JOIN|FULL JOIN)\s+(\w+)'
        matches = re.finditer(from_pattern, query, re.IGNORECASE)
        
        for match in matches:
            table = match.group(1).lower()
            if table not in tables:
                tables.append(table)
        
        return tables
    
    def _check_table_access(self, context: SecurityContext) -> None:
        """Check if accessed tables are allowed"""
        for table in context.tables_accessed:
            if table in FORBIDDEN_TABLES:
                context.violations.append(
                    f"❌ Access to operational table '{table}' is FORBIDDEN"
                )
                context.risk_level = "BLOCKED"
            elif table not in ALLOWED_TABLES:
                if not self.allow_operational_tables:
                    context.violations.append(
                        f"⚠️  Table '{table}' is not in whitelist"
                    )
                    if context.risk_level != "BLOCKED":
                        context.risk_level = "WARNING"
    
    def _is_aggregation(self, query: str) -> bool:
        """Check if query uses aggregation functions"""
        agg_functions = [
            'COUNT', 'SUM', 'AVG', 'MIN', 'MAX', 
            'GROUP_CONCAT', 'STRING_AGG', 'GROUP BY'
        ]
        
        query_upper = query.upper()
        for func in agg_functions:
            if func in query_upper:
                return True
        return False
    
    def _has_limit_clause(self, query: str) -> bool:
        """Check if query has LIMIT clause"""
        return bool(re.search(r'\bLIMIT\s+\d+', query, re.IGNORECASE))
    
    def _extract_limit_value(self, query: str) -> Optional[int]:
        """Extract LIMIT value from query"""
        match = re.search(r'\bLIMIT\s+(\d+)', query, re.IGNORECASE)
        if match:
            return int(match.group(1))
        return None
    
    def _check_row_limit(self, context: SecurityContext) -> None:
        """Check and enforce row limits"""
        if not context.is_read_only:
            return
        
        # For aggregations, lower limit
        if context.is_aggregation:
            required_limit = ROW_LIMITS['SELECT_AGGREGATION']
        else:
            required_limit = ROW_LIMITS['SELECT']
        
        if not context.has_row_limit:
            if self.enforce_row_limit:
                context.violations.append(
                    f"⚠️  No LIMIT clause found. Recommended: LIMIT {required_limit}"
                )
                if context.risk_level == "SAFE":
                    context.risk_level = "WARNING"
        else:
            if context.row_limit > self.max_row_limit:
                context.violations.append(
                    f"❌ LIMIT {context.row_limit} exceeds maximum {self.max_row_limit}"
                )
                context.risk_level = "BLOCKED"
    
    def get_statistics(self) -> Dict:
        """Get validation statistics"""
        total_checked = (self.safe_queries + self.warnings + self.blocked_queries)
        return {
            'total_validations': self.total_validations,
            'safe_queries': self.safe_queries,
            'warnings': self.warnings,
            'blocked_queries': self.blocked_queries,
            'safe_percentage': round(
                (self.safe_queries / total_checked * 100) if total_checked > 0 else 0, 1
            )
        }


# ============================================================================
# SECURITY REPORT
# ============================================================================

class SecurityReport:
    """Generate security validation reports"""
    
    @staticmethod
    def format_context(context: SecurityContext) -> str:
        """Format security context as readable report"""
        lines = []
        
        # Header
        emoji = "✅" if context.risk_level == "SAFE" else "⚠️" if context.risk_level == "WARNING" else "❌"
        lines.append(f"\n{emoji} Security Validation Report")
        lines.append("=" * 80)
        
        # Risk level
        lines.append(f"Risk Level: {context.risk_level}")
        lines.append(f"Operation: {context.operation_type.value}")
        lines.append(f"Read-Only: {context.is_read_only}")
        
        # Tables
        if context.tables_accessed:
            lines.append(f"Tables: {', '.join(context.tables_accessed)}")
        
        # Row limits
        if context.is_read_only:
            lines.append(f"Aggregation: {context.is_aggregation}")
            lines.append(f"Has LIMIT: {context.has_row_limit}")
            if context.row_limit:
                lines.append(f"LIMIT Value: {context.row_limit}")
        
        # Violations
        if context.violations:
            lines.append("\nViolations:")
            for violation in context.violations:
                lines.append(f"  {violation}")
        
        # Query preview
        lines.append("\nQuery Preview:")
        query_preview = context.query[:200] + "..." if len(context.query) > 200 else context.query
        lines.append(f"  {query_preview}")
        
        lines.append("=" * 80)
        return "\n".join(lines)
    
    @staticmethod
    def format_statistics(stats: Dict) -> str:
        """Format statistics as report"""
        lines = []
        lines.append("\n📊 Security Validation Statistics")
        lines.append("=" * 80)
        lines.append(f"Total Validations: {stats['total_validations']}")
        lines.append(f"✅ Safe Queries: {stats['safe_queries']}")
        lines.append(f"⚠️  Warnings: {stats['warnings']}")
        lines.append(f"❌ Blocked: {stats['blocked_queries']}")
        lines.append(f"Safe Percentage: {stats['safe_percentage']}%")
        lines.append("=" * 80)
        return "\n".join(lines)


# ============================================================================
# DEMO & TESTING
# ============================================================================

def demo():
    """Demo the security validator"""
    print("🔒 Security Validator Demo\n")
    
    validator = SecurityValidator(
        enforce_row_limit=True,
        max_row_limit=50000
    )
    
    # Test queries
    test_cases = [
        {
            "name": "✅ Safe READ with LIMIT",
            "query": "SELECT * FROM dim_candidate LIMIT 1000"
        },
        {
            "name": "❌ INSERT forbidden",
            "query": "INSERT INTO fact_candidature VALUES (...)"
        },
        {
            "name": "❌ DELETE forbidden",
            "query": "DELETE FROM dim_skill WHERE id > 100"
        },
        {
            "name": "❌ Operational table access",
            "query": "SELECT * FROM candidate WHERE is_active = true"
        },
        {
            "name": "⚠️  No LIMIT clause",
            "query": "SELECT * FROM fact_interview JOIN dim_candidate"
        },
        {
            "name": "❌ LIMIT exceeds max",
            "query": "SELECT * FROM dim_job_offer LIMIT 100000"
        },
        {
            "name": "✅ Aggregation with LIMIT",
            "query": """
                SELECT 
                    primary_domain, 
                    COUNT(*) as count
                FROM fact_candidature
                GROUP BY primary_domain
                LIMIT 1000
            """
        },
    ]
    
    for test in test_cases:
        print(f"\n{'='*80}")
        print(f"Test: {test['name']}")
        print(f"{'='*80}")
        
        context = validator.validate(test['query'])
        print(SecurityReport.format_context(context))
    
    # Print statistics
    stats = validator.get_statistics()
    print(SecurityReport.format_statistics(stats))


if __name__ == "__main__":
    demo()
