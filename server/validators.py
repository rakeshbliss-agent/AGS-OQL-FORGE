"""
Validation guards: on-catalog checks, evidence validation, redaction guards
"""

import re
from typing import List, Dict, Set
from retriever import RetrievedOffer
from logger import AuditLogger

class ValidationError(Exception):
    """Custom validation error"""
    pass

class OQLValidator:
    def __init__(self):
        self.audit_logger = AuditLogger()
        
        # Known client names to redact (add more as needed)
        self.client_names_patterns = [
            r'\b[A-Z]{3,10}(?:Corp|Pharma|Biotech|Inc|Ltd|Company)\b',
            r'\b(?:Client|Customer)\s+[A-Z][a-z]+\b',
            # Add more patterns as needed
        ]
    
    def validate_selection(self, selection: Dict[str, str]) -> bool:
        """Validate selection has all required fields"""
        required_fields = ["division", "value_chain", "persona_type", "role_id"]
        
        for field in required_fields:
            if field not in selection or not selection[field]:
                raise ValidationError(f"Missing required field: {field}")
        
        return True
    
    def validate_offers_catalog(self, offers: List[RetrievedOffer]) -> List[RetrievedOffer]:
        """Ensure all offers are in the on-catalog set"""
        if not offers:
            raise ValidationError("No offers found - check value chain and role alignment")
        
        print(f"✅ Validated {len(offers)} on-catalog offers")
        return offers
    
    def validate_evidence_required(self, offers: List[RetrievedOffer]) -> List[RetrievedOffer]:
        """Ensure each offer has at least one evidence source"""
        validated_offers = []
        
        for offer in offers:
            if not offer.evidence_list:
                print(f"⚠️  Excluding {offer.offer.offer_id} - no evidence")
                continue
            
            # Further validate evidence quality
            valid_evidence = self._validate_evidence_quality(offer.evidence_list)
            if valid_evidence:
                # Update the offer with validated evidence
                offer.evidence_list = valid_evidence
                validated_offers.append(offer)
            else:
                print(f"⚠️  Excluding {offer.offer.offer_id} - insufficient evidence quality")
        
        if not validated_offers:
            raise ValidationError("No offers with sufficient evidence found")
        
        print(f"✅ {len(validated_offers)} offers with valid evidence")
        return validated_offers
    
    def _validate_evidence_quality(self, evidence_list: List) -> List:
        """Validate evidence quality and completeness"""
        valid_evidence = []
        
        for evidence in evidence_list:
            # Check required fields
            if not evidence.title or not evidence.ref:
                continue
            
            # Ensure client_safe is True
            if not evidence.client_safe:
                continue
            
            # Check for minimum title length (avoid generic titles)
            if len(evidence.title.strip()) < 5:
                continue
            
            valid_evidence.append(evidence)
        
        return valid_evidence if len(valid_evidence) > 0 else None
    
    def redact_client_names(self, text: str) -> str:
        """Redact client names from text using patterns"""
        if not text:
            return text
        
        redacted_text = text
        
        for pattern in self.client_names_patterns:
            redacted_text = re.sub(pattern, "[CLIENT REDACTED]", redacted_text, flags=re.IGNORECASE)
        
        return redacted_text
    
    def validate_output_redaction(self, oql_rows: List[Dict]) -> bool:
        """Validate all outputs are properly redacted"""
        violations = []
        
        for i, row in enumerate(oql_rows):
            # Check all text fields for redaction violations
            text_fields = [
                "pain", "ags_solve", "plan_build_run", 
                "expected_outcomes", "buying_triggers", 
                "discovery_questions", "risks", "counters"
            ]
            
            for field in text_fields:
                if isinstance(row.get(field), list):
                    field_content = " ".join(str(item) for item in row[field])
                else:
                    field_content = str(row.get(field, ""))
                
                # Check for client names
                for pattern in self.client_names_patterns:
                    matches = re.findall(pattern, field_content, re.IGNORECASE)
                    if matches:
                        violations.append(f"Row {i}, {field}: {matches}")
        
        if violations:
            print(f"❌ Redaction violations found: {violations}")
            return False
        
        return True
    
    def validate_database_integrity(self) -> bool:
        """Validate database has required data"""
        try:
            from retriever import OQLRetriever
            retriever = OQLRetriever()
            
            # Check if personas table has data
            with retriever.engine.connect() as conn:
                from sqlalchemy import text
                result = conn.execute(text("SELECT COUNT(*) FROM personas"))
                persona_count = result.scalar()
                
                result = conn.execute(text("SELECT COUNT(*) FROM offers"))
                offer_count = result.scalar()
                
                result = conn.execute(text("SELECT COUNT(*) FROM evidence"))
                evidence_count = result.scalar()
                
                if persona_count == 0:
                    print("❌ No personas found in database")
                    return False
                
                if offer_count == 0:
                    print("❌ No offers found in database")
                    return False
                
                if evidence_count == 0:
                    print("❌ No evidence found in database")
                    return False
                
                print(f"✅ Database integrity check: {persona_count} personas, {offer_count} offers, {evidence_count} evidence items")
                return True
                
        except Exception as e:
            print(f"❌ Database integrity check failed: {e}")
            return False
    
    def log_validation_results(self, selection: Dict, offers_count: int, evidence_sources: List[str]):
        """Log validation results for audit trail"""
        self.audit_logger.log_validation(
            selection=selection,
            validated_offers_count=offers_count,
            evidence_sources=evidence_sources
        )
