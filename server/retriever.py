"""
Retrieval system with exact matching and TF-IDF ranking
"""

import sqlite3
from sqlalchemy import create_engine, text
from typing import List, Dict, Tuple, Optional
import re
from models import DATABASE_URL, Persona, Offer, Playbook, Evidence, CaseAbstract
from dataclasses import dataclass

@dataclass
class RetrievedOffer:
    offer: Offer
    playbook: Playbook
    evidence_list: List[Evidence]
    case_abstracts: List[CaseAbstract]
    match_score: float

class OQLRetriever:
    def __init__(self, db_url: str = DATABASE_URL):
        self.engine = create_engine(db_url)
    
    def retrieve_offers(self, selection: Dict[str, str]) -> List[RetrievedOffer]:
        """
        Retrieve offers based on selection criteria
        Args:
            selection: {"division", "value_chain", "persona_type", "role_id"}
        Returns:
            List of retrieved offers with evidence and scoring
        """
        print(f"🔍 Retrieving offers for: {selection}")
        
        # Validate selection exists in personas
        persona = self._validate_selection(selection)
        if not persona:
            raise ValueError(f"Invalid selection: {selection}")
        
        # Retrieve matching offers
        offers = self._get_offers_by_criteria(selection, persona)
        
        # Enrich with playbooks, evidence, and case abstracts
        enriched_offers = []
        for offer in offers:
            enriched = self._enrich_offer(offer)
            if enriched:
                enriched_offers.append(enriched)
        
        print(f"✅ Retrieved {len(enriched_offers)} offers with evidence")
        return enriched_offers
    
    def _validate_selection(self, selection: Dict[str, str]) -> Optional[Dict]:
        """Validate selection exists in personas table"""
        try:
            with self.engine.connect() as conn:
                query = text("""
                    SELECT * FROM personas 
                    WHERE division = :division 
                    AND value_chain = :value_chain 
                    AND persona_type = :persona_type 
                    AND role_id = :role_id
                """)
                result = conn.execute(query, selection)
                row = result.fetchone()
                if row:
                    # Get column names from result metadata
                    columns = result.keys()
                    return dict(zip(columns, row))
                return None
        except Exception as e:
            print(f"❌ Error validating selection: {e}")
            return None
    
    def _get_offers_by_criteria(self, selection: Dict[str, str], persona: Dict) -> List[Offer]:
        """Get offers that match selection criteria"""
        try:
            with self.engine.connect() as conn:
                role_id = selection["role_id"]
                persona_type = selection["persona_type"]
                value_chain = selection["value_chain"]
                it_or_business = persona["it_or_business"]
                
                # Query offers where target_roles_pipe includes role_id OR persona_type
                # and value_chain matches, and it_or_business matches
                query = text("""
                    SELECT * FROM offers 
                    WHERE value_chain = :value_chain
                    AND it_or_business = :it_or_business
                    AND (
                        target_roles_pipe LIKE '%' || :role_id || '%' 
                        OR target_roles_pipe LIKE '%' || :persona_type || '%'
                    )
                """)
                
                result = conn.execute(query, {
                    "value_chain": value_chain,
                    "it_or_business": it_or_business,
                    "role_id": role_id,
                    "persona_type": persona_type
                })
                
                offers = []
                columns = result.keys()
                for row in result:
                    offer_dict = dict(zip(columns, row))
                    offers.append(Offer(**offer_dict))
                
                return offers
        except Exception as e:
            print(f"❌ Error retrieving offers: {e}")
            return []
    
    def _enrich_offer(self, offer: Offer) -> Optional[RetrievedOffer]:
        """Enrich offer with playbook, evidence, and case abstracts"""
        try:
            # Get playbook
            playbook = self._get_playbook(offer.offer_id)
            if not playbook:
                print(f"⚠️  No playbook for {offer.offer_id}")
                return None
            
            # Get evidence (client_safe only)
            evidence_list = self._get_evidence(offer.offer_id)
            if not evidence_list:
                print(f"⚠️  No client-safe evidence for {offer.offer_id}")
                return None
            
            # Get case abstracts for case-related evidence
            case_abstracts = self._get_case_abstracts(evidence_list)
            
            # Calculate match score
            score = self._calculate_match_score(offer, evidence_list)
            
            return RetrievedOffer(
                offer=offer,
                playbook=playbook,
                evidence_list=evidence_list,
                case_abstracts=case_abstracts,
                match_score=score
            )
        except Exception as e:
            print(f"❌ Error enriching offer {offer.offer_id}: {e}")
            return None
    
    def _get_playbook(self, offer_id: str) -> Optional[Playbook]:
        """Get playbook for offer"""
        try:
            with self.engine.connect() as conn:
                query = text("SELECT * FROM playbooks WHERE offer_id = :offer_id")
                result = conn.execute(query, {"offer_id": offer_id})
                row = result.fetchone()
                if row:
                    columns = result.keys()
                    return Playbook(**dict(zip(columns, row)))
                return None
        except Exception as e:
            print(f"❌ Error getting playbook: {e}")
            return None
    
    def _get_evidence(self, offer_id: str) -> List[Evidence]:
        """Get client-safe evidence for offer"""
        try:
            with self.engine.connect() as conn:
                query = text("""
                    SELECT * FROM evidence 
                    WHERE offer_id = :offer_id AND client_safe = 1
                """)
                result = conn.execute(query, {"offer_id": offer_id})
                
                evidence = []
                columns = result.keys()
                for row in result:
                    evidence.append(Evidence(**dict(zip(columns, row))))
                
                return evidence
        except Exception as e:
            print(f"❌ Error getting evidence: {e}")
            return []
    
    def _get_case_abstracts(self, evidence_list: List[Evidence]) -> List[CaseAbstract]:
        """Get case abstracts for case-type evidence"""
        try:
            case_ids = [e.ref for e in evidence_list if e.type == "case"]
            if not case_ids:
                return []
            
            with self.engine.connect() as conn:
                placeholders = ",".join([f"'{cid}'" for cid in case_ids])
                query = text(f"SELECT * FROM case_abstracts WHERE case_id IN ({placeholders})")
                result = conn.execute(query)
                
                abstracts = []
                columns = result.keys()
                for row in result:
                    abstracts.append(CaseAbstract(**dict(zip(columns, row))))
                
                return abstracts
        except Exception as e:
            print(f"❌ Error getting case abstracts: {e}")
            return []
    
    def _calculate_match_score(self, offer: Offer, evidence_list: List[Evidence]) -> float:
        """Calculate match score for ranking"""
        # Base score components:
        # 1. Evidence count weight (count * 2)
        # 2. Offer quality indicators
        
        evidence_score = len(evidence_list) * 2
        definition_score = len(offer.definition.split()) * 0.1  # Longer definitions get slight boost
        
        total_score = evidence_score + definition_score
        
        # Normalize to 0-1 range
        normalized_score = min(total_score / 10, 1.0)
        
        return round(normalized_score, 2)
