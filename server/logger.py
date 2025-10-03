"""
Structured audit logging per generation event
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Any

class AuditLogger:
    def __init__(self, log_dir: str = "logs"):
        self.log_dir = log_dir
        self._ensure_log_dir()
    
    def _ensure_log_dir(self):
        """Ensure log directory exists"""
        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir)
    
    def log_generation_event(self, 
                           selection: Dict[str, str], 
                           offers_generated: int,
                           sources_used: List[str],
                           evidence_count: int,
                           processing_time_ms: float):
        """Log a complete OQL generation event"""
        
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": "generation",
            "selection": selection,
            "results": {
                "offers_generated": offers_generated,
                "evidence_count": evidence_count,
                "processing_time_ms": processing_time_ms
            },
            "sources_used": sources_used,
            "audit_status": "successful"
        }
        
        self._write_log_entry("generation", log_entry)
    
    def log_validation(self, 
                      selection: Dict[str, str],
                      validated_offers_count: int,
                      evidence_sources: List[str]):
        """Log validation results"""
        
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": "validation",
            "selection": selection,
            "validation_results": {
                "validated_offers": validated_offers_count,
                "evidence_sources": evidence_sources
            },
            "audit_status": "validated"
        }
        
        self._write_log_entry("validation", log_entry)
    
    def log_error(self, error_type: str, error_message: str, selection: Dict[str, str] = None):
        """Log error events"""
        
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": "error",
            "error_type": error_type,
            "error_message": error_message,
            "selection": selection,
            "audit_status": "error"
        }
        
        self._write_log_entry("error", log_entry)
    
    def log_export(self, 
                  selection: Dict[str, str],
                  export_format: str,
                  file_size_bytes: int,
                  row_count: int):
        """Log export events"""
        
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": "export",
            "selection": selection,
            "export_details": {
                "format": export_format,
                "file_size_bytes": file_size_bytes,
                "row_count": row_count
            },
            "audit_status": "exported"
        }
        
        self._write_log_entry("export", log_entry)
    
    def _write_log_entry(self, log_type: str, log_entry: Dict[str, Any]):
        """Write log entry to appropriate file"""
        log_file = os.path.join(self.log_dir, f"{log_type}.jsonl")
        
        try:
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")
        except Exception as e:
            print(f"❌ Failed to write log entry: {e}")
    
    def get_audit_trail(self, start_date: str = None, end_date: str = None) -> List[Dict[str, Any]]:
        """Retrieve audit trail for specified date range"""
        # Implementation would read and filter log files
        # For now, return empty list
        return []
    
    def clean_old_logs(self, days_to_keep: int = 30):
        """Clean up old log files"""
        # Implementation would delete old log files
        pass
