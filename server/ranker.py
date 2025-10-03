"""
Ranking system based on evidence density and persona fit
"""

from typing import List, Dict
from retriever import RetrievedOffer

class OQLRanker:
    def __init__(self):
        # Scoring weights
        self.WEIGHTS = {
            "evidence_count": 2.0,      # Evidence count * 2
            "role_match": 1.0,          # Direct role match
            "trigger_density": 1.0,     # Number of buying triggers
            "outcome_specificity": 0.5  # Specific vs generic outcomes
        }
    
    def rank_offers(self, offers: List[RetrievedOffer], selection: Dict[str, str]) -> List[RetrievedOffer]:
        """
        Rank offers by suitability score
        Args:
            offers: List of RetrievedOffer objects
            selection: Selection criteria for persona matching
        Returns:
            Ranked list of offers (highest score first)
        """
        print(f"📊 Ranking {len(offers)} offers")
        
        scored_offers = []
        
        for offer in offers:
            score = self._calculate_suitability_score(offer, selection)
            scored_offers.append((offer, score))
        
        # Sort by score descending
        ranked_scored = sorted(scored_offers, key=lambda x: x[1], reverse=True)
        
        ranked_offers = []
        for offer, score in ranked_scored:
            # Update the match_score with calculated score
            offer.match_score = score
            ranked_offers.append(offer)
            print(f"  {offer.offer.offer_id}: {score:.2f} score")
        
        print(f"✅ Ranked {len(ranked_offers)} offers")
        return ranked_offers
    
    def _calculate_suitability_score(self, offer: RetrievedOffer, selection: Dict[str, str]) -> float:
        """Calculate comprehensive suitability score"""
        
        # 1. Evidence count weight (evidence_count * 2)
        evidence_score = len(offer.evidence_list) * self.WEIGHTS["evidence_count"]
        
        # 2. Role match score (exact role match = 1, persona match = 0.5)
        role_score = self._calc_role_match_score(offer, selection) * self.WEIGHTS["role_match"]
        
        # 3. Trigger density score (more triggers = better)
        trigger_score = self._calc_trigger_density_score(offer) * self.WEIGHTS["trigger_density"]
        
        # 4. Outcome specificity score (specific outcomes score higher)
        outcome_score = self._calc_outcome_specificity_score(offer) * self.WEIGHTS["outcome_specificity"]
        
        # Combine scores
        total_score = evidence_score + role_score + trigger_score + outcome_score
        
        # Normalize to 0-1 range
        max_possible = (10 * self.WEIGHTS["evidence_count"] + 
                       self.WEIGHTS["role_match"] + 
                       self.WEIGHTS["trigger_density"] + 
                       self.WEIGHTS["outcome_specificity"])
        
        normalized_score = min(total_score / max_possible, 1.0)
        
        return round(normalized_score, 3)
    
    def _calc_role_match_score(self, offer: RetrievedOffer, selection: Dict[str, str]) -> float:
        """Calculate role match score"""
        role_id = selection["role_id"]
        persona_type = selection["persona_type"]
        
        target_roles = offer.offer.target_roles_pipe.lower()
        
        # Exact role match gets highest score
        if role_id.lower() in target_roles:
            return 1.0
        
        # Persona type match gets lower score
        if persona_type.lower() in target_roles:
            return 0.7
        
        # Partial match in role name
        role_name_words = role_id.lower().split("_")
        for word in role_name_words:
            if word in target_roles:
                return 0.3
        
        return 0.0
    
    def _calc_trigger_density_score(self, offer: RetrievedOffer) -> float:
        """Calculate buying trigger density score"""
        if not offer.playbook.buying_triggers_pipe:
            return 0.0
        
        triggers = [t.strip() for t in offer.playbook.buying_triggers_pipe.split("|") if t.strip()]
        
        # More triggers = higher score (up to max of 1.0 for 4+ triggers)
        trigger_count = len(triggers)
        return min(trigger_count / 4.0, 1.0)
    
    def _calc_outcome_specificity_score(self, offer: RetrievedOffer) -> float:
        """Calculate outcome specificity score"""
        if not offer.playbook.outcomes_pipe:
            return 0.0
        
        outcomes = [o.strip() for o in offer.playbook.outcomes_pipe.split("|") if o.strip()]
        
        specificity_total = 0
        for outcome in outcomes:
            # Score based on specificity indicators
            specificity_indicators = [
                "%", "faster", "improvement", "reduction", 
                "increase", "decrease", "better", "higher", "lower"
            ]
            
            outcome_lower = outcome.lower()
            count = sum(1 for indicator in specificity_indicators if indicator in outcome_lower)
            
            # Specific percentages or metrics get higher scores
            if "%" in outcome_lower or any(word in outcome_lower for word in ["faster", "improvement", "reduction"]):
                count += 2
            
            specificity_total += min(count, 3)  # Cap per outcome
        
        # Normalize based on number of outcomes
        if outcomes:
            avg_specificity = specificity_total / len(outcomes)
            return min(avg_specificity / 3.0, 1.0)
        
        return 0.0
    
    def get_ranking_explanation(self, offer: RetrievedOffer, selection: Dict[str, str]) -> Dict[str, float]:
        """Get explanation of ranking factors for offer"""
        explanation = {
            "evidence_count_score": len(offer.evidence_list) * self.WEIGHTS["evidence_count"],
            "role_match_score": self._calc_role_match_score(offer, selection) * self.WEIGHTS["role_match"],
            "trigger_density_score": self._calc_trigger_density_score(offer) * self.WEIGHTS["trigger_density"],
            "outcome_specificity_score": self._calc_outcome_specificity_score(offer) * self.WEIGHTS["outcome_specificity"]
        }
        
        total = sum(explanation.values())
        explanation["total_score"] = total
        
        return explanation
