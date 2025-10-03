"""
OQL row composer with offer-specific persona-contextualized generation
"""

import json
from typing import List, Dict, Any
from retriever import RetrievedOffer
from validators import OQLValidator
from models import Source, OQLRow

class OQLComposer:
    def __init__(self):
        self.validator = OQLValidator()
        self.max_rows = 10
        self.min_rows = 5
    
    def limit_rows(self, rows: List[Dict[str, Any]], min_rows: int = None, max_rows: int = None) -> List[Dict[str, Any]]:
        """Utility to enforce row count limits"""
        if min_rows is None:
            min_rows = self.min_rows
        if max_rows is None:
            max_rows = self.max_rows
            
        # Apply max limit
        limited_rows = rows[:max_rows]
        
        # Ensure minimum rows if we have enough valid data
        if len(limited_rows) < min_rows and len(rows) >= min_rows:
            # Fill remaining with lower-quality rows
            remaining_rows = rows[max_rows:]
            limited_rows.extend(remaining_rows[:min_rows - len(limited_rows)])
        
        return limited_rows
    
    def compose_oql_rows(self, offers: List[RetrievedOffer], selection: Dict[str, str]) -> List[Dict[str, Any]]:
        """
        Compose OQL rows from retrieved offers
        Returns list of dictionaries that conform to OQLRow schema
        """
        print(f"🎯 Composing OQL rows from {len(offers)} offers")
        
        if not offers:
            return []
        
        # Rank offers by quality
        ranked_offers = self._rank_offers(offers)
        
        # Compose rows from top offers
        oql_rows = []
        for offer_data in ranked_offers[:self.max_rows]:
            row = self._compose_single_row(offer_data, selection)
            if row:
                oql_rows.append(row)
        
        # Ensure minimum rows if possible
        if len(oql_rows) < self.min_rows and len(ranked_offers) >= self.min_rows:
            # Fill remaining with lower-quality offers
            for offer_data in ranked_offers[self.max_rows:self.min_rows]:
                row = self._compose_single_row(offer_data, selection)
                if row:
                    oql_rows.append(row)
        
        print(f"✅ Composed {len(oql_rows)} OQL rows")
        return oql_rows
    
    def _rank_offers(self, offers: List[RetrievedOffer]) -> List[RetrievedOffer]:
        """Rank offers by evidence score and quality"""
        return sorted(offers, key=lambda x: x.match_score, reverse=True)
    
    def _compose_single_row(self, offer_data: RetrievedOffer, selection: Dict[str, str]) -> Dict[str, Any]:
        """Compose a single OQL row from offer data"""
        try:
            offer = offer_data.offer
            playbook = offer_data.playbook
            evidence_list = offer_data.evidence_list
            
            # Get offer-specific opportunity contextualized for persona
            opportunity = self._get_offer_specific_opportunity(offer, selection)
            
            # Create sources list
            sources = self._create_sources_list(evidence_list)
            
            # Ensure we have sources (evidence requirement)
            if not sources:
                print(f"⚠️  Skipping {offer.offer_id} - no evidence sources")
                return None
            
            oql_row = {
                "offer_id": offer.offer_id,
                "offer_name": opportunity["offer_name"],
                "pain": opportunity["pain"],
                "ags_solve": opportunity["ags_solve"],
                "plan_build_run": opportunity["plan_build_run"],
                "expected_outcomes": opportunity["expected_outcomes"],
                "buying_triggers": opportunity["buying_triggers"],
                "discovery_questions": opportunity["discovery_questions"],
                "risks_counters": opportunity["risks_counters"],
                "sources": sources,
                "evidence_score": offer_data.match_score,
                # Keep legacy fields for backward compatibility
                "risks": [risk.split(":")[0] for risk in opportunity["risks_counters"]][:2],
                "counters": [counter.split("*")[1].rstrip("*") for counter in opportunity["risks_counters"]][:2],
            }
            
            # Validate and redact
            oql_row = self._apply_redaction(oql_row)
            
            return oql_row
            
        except Exception as e:
            print(f"❌ Error composing row for {offer_data.offer.offer_id}: {e}")
            return None
    
    def _extract_pipe_data(self, pipe_string: str, data_type: str) -> List[str]:
        """Extract list from pipe-delimited string"""
        if not pipe_string:
            return []
        
        items = [item.strip() for item in pipe_string.split("|") if item.strip()]
        
        # Add some defaults for missing categories
        if not items:
            defaults = {
                "pain": ["Process inefficiency identified"],
                "outcome": ["Improved operational efficiency"],
                "trigger": ["Business need identified"],
                "discovery": ["What are your current challenges?"],
                "risk": ["Implementation risks"],
                "counter": ["Mitigation strategies available"]
            }
            return defaults.get(data_type, [])
        
        return items
    
    def _format_risks_counters(self, risks: List[str], counters: List[str]) -> List[str]:
        """Format risks and counters as paired text (Risk: Counter in italics)"""
        paired = []
        
        # Pair risks with counters
        for i in range(max(len(risks), len(counters))):
            risk = risks[i] if i < len(risks) else "Implementation complexity"
            counter = counters[i] if i < len(counters) else "Phased implementation approach"
            
            paired.append(f"{risk}: *{counter}*")
        
        return paired
    
    def _create_sources_list(self, evidence_list: List) -> List[Source]:
        """Create sources list from evidence as Source objects"""
        sources = []
        
        for evidence in evidence_list:
            sources.append({
                "type": evidence.type,
                "ref": evidence.ref
            })
        
        return sources
    
    def _get_offer_specific_opportunity(self, offer, selection) -> Dict[str, Any]:
        """Generate offer-specific opportunity contextualized for the stakeholder persona"""
        
        # Get offer details
        offer_id = offer.offer_id
        offer_name = offer.offer_name
        offer_value_chain = offer.value_chain
        offer_practice = offer.practice
        
        # Get persona context
        persona_type = selection.get('persona_type', '')
        division = selection.get('division', '')
        
        # Critical: Only contextualize for persona, don't change the core offer content
        # This means MSL offers stay MSL-focused, Research offers stay Research-focused
        
        # Define offer-specific opportunities (offer-specific content, persona-contextualized messaging)
        offer_specific_templates = {
            # Clinical Offer Templates
            "O-CLIN-TRIAL-MGR": {
                "base_pain": "Manual clinical trial processes and lack of real-time visibility",
                "base_solve": "Clinical trial management platform with automated workflows and real-time monitoring",
                "expected_outcomes": ["40% reduction in trial setup time", "25% faster patient enrollment", "30% improvement in trial efficiency"],
                "buying_triggers": ["Delayed trial timelines", "Recruitment challenges", "Increasing trial costs"],
                "discovery_questions": ["What's your average site activation timeline?", "How many patients do you typically overscreen?", "What's your cost per enrolled patient?"],
                "risks_counters": ["Data integration complexity: *Prebuilt connectors and migration support*", "Change management: *Comprehensive training and transition planning*"]
            },
            
            "O-CLINICAL-DECISIONS-PLATFORM": {
                "base_pain": "Manual clinical decision-making processes and inconsistent treatment protocols",
                "base_solve": "AI-powered clinical decision support platform with evidence-based protocols and real-time clinical guidance",
                "expected_outcomes": ["35% reduction in clinical decision time", "40% improvement in protocol adherence", "25% decrease in adverse events"],
                "buying_triggers": ["Regulatory compliance pressure", "Inconsistent treatment protocols", "Clinical outcome variances"],
                "discovery_questions": ["How do you currently standardize clinical decisions?", "What clinical decision tools do you use?", "What are your biggest clinical protocol challenges?"],
                "risks_counters": ["Clinical workflow disruption: *Gradual rollout with clinician champions*", "Regulatory compliance: *Built-in audit trails and compliance frameworks*"]
            },
            
            "O-PATIENT-ENGAGEMENT": {
                "base_pain": "Patient retention challenges and decentralized trial complexity",
                "base_solve": "Comprehensive patient engagement platform with hybrid trial support and retention analytics",
                "expected_outcomes": ["45% improvement in patient retention", "50% reduction in site visits", "Better patient-reported outcome collection"],
                "buying_triggers": ["Patient dropout rates above target", "Increasing decentralization requirements", "Need for better patient engagement metrics"],
                "discovery_questions": ["What's your current patient retention rate?", "How many trials are you decentralizing?", "What patient engagement tools do you currently use?"],
                "risks_counters": ["Technology adoption: *User-friendly interfaces with patient training*", "Trial complexity: *Scalable architecture supporting multiple trial designs*"]
            },
            
            # Research Offer Templates
            "O-RESEARCH-DATA-PLATFORM": {
                "base_pain": "Fragmented research data management and lack of cross-functional collaboration",
                "base_solve": "Integrated research data platform enabling seamless data collaboration and AI-powered analytics",
                "expected_outcomes": ["50% reduction in data processing time", "40% improvement in research collaboration", "30% faster insights generation"],
                "buying_triggers": ["Data silos across research functions", "Pressure to accelerate R&D timelines", "Need for better collaboration tools"],
                "discovery_questions": ["How do research teams currently share data?", "What's your average data processing time?", "Which research bottlenecks cause the most delays?"],
                "risks_counters": ["Data integration complexity: *Prebuilt research system connectors*", "User adoption: *Research-centric UX with collaborative features*"]
            },
            
            "O-CLINICAL-STUDY-DESIGN": {
                "base_pain": "Manual clinical study design processes and inefficient protocol optimization",
                "base_solve": "AI-powered clinical study design platform with automated protocol optimization and predictive modeling",
                "expected_outcomes": ["60% faster protocol development", "35% improvement in study feasibility", "25% reduction in design iterations"],
                "buying_triggers": ["Increasing R&D costs", "Long protocol development cycles", "Regulatory design requirements"],
                "discovery_questions": ["How long does protocol development typically take?", "What study design tools do you currently use?", "What are your biggest design challenges?"],
                "risks_counters": ["Scientific validity: *Collaboration with clinical research teams*", "Regulatory approval: *Prebuilt regulatory compliance frameworks*"]
            },
            
            "O-DRUG-SAFETY-PLATFORM": {
                "base_pain": "Manual drug safety monitoring and reactive adverse event management",
                "base_solve": "Integrated drug safety platform with automated AE detection, risk assessment, and regulatory reporting",
                "expected_outcomes": ["70% reduction in AE reporting time", "50% improvement in safety signal detection", "Enhanced regulatory compliance"],
                "buying_triggers": ["Regulatory scrutiny on safety reporting", "Increasing AE volumes", "Complex safety data requirements"],
                "discovery_questions": ["How do you currently detect safety signals?", "What's your AE reporting timeline?", "Which safety processes are most manual?"],
                "risks_counters": ["Regulatory compliance: *Built-in reporting frameworks*", "Data complexity: *Automated data standardization*"]
            },
            
            # Manufacturing Offer Templates
            "O-GOLDEN-BATCH": {
                "base_pain": "Reactive quality control and lack of batch optimization insights",
                "base_solve": "AI-powered batch optimization platform with predictive quality analytics and continuous improvement", 
                "expected_outcomes": ["30% improvement in batch consistency", "45% reduction in quality deviations", "25% increase in yield"],
                "buying_triggers": ["Inconsistent batch quality", "Increasing quality deviations", "Yield optimization pressure"],
                "discovery_questions": ["What's your current batch success rate?", "How often do quality deviations occur?", "What quality control tools do you use?"],
                "risks_counters": ["Production disruption: *Pilot implementation with parallel systems*", "Staff training: *Comprehensive operator training program*"]
            },
            
            "O-AUDIT-KIT": {
                "base_pain": "Manual audit preparation and reactive compliance management",
                "base_solve": "Automated audit preparation platform with real-time compliance monitoring and intelligent document management",
                "expected_outcomes": ["80% reduction in audit prep time", "95% audit readiness score", "Zero critical findings"],
                "buying_triggers": ["Regulatory audit pressure", "Manual compliance processes", "Document management challenges"],
                "discovery_questions": ["How long does audit preparation typically take?", "What compliance monitoring tools do you use?", "What are your biggest audit challenges?"],
                "risks_counters": ["System integration: *Phased rollout with data migration*", "Staff adoption: *User training and change management*"]
            },
            
            # Commercial Offer Templates
            "O-MSL-SLIDES": {
                "base_pain": "Time-to-deck too slow|Citation hygiene issues|Audience-specific variations",
                "base_solve": "Automated commercial processes: Assemble audience-specific evidence-linked decks with approval lineage; change diffs keep content fresh",
                "expected_outcomes": ["40-60% faster deck turnaround", "consistent claims across all audiences", "streamlined MLR processes"],
                "buying_triggers": ["Congress upcoming", "Label update", "New data publication"],
                "discovery_questions": ["What are your priority audiences/regions?", "What are your MLR steps?", "How often do you update decks?"],
                "risks_counters": ["Off-label risk: *Policy prompts*", "Regulatory pushback: *Immutable logs*"]
            },
            
            "O-PRECISION-MEDICINE": {
                "base_pain": "Manual biomarker analysis and lack of personalized treatment insights",
                "base_solve": "AI-powered precision medicine platform with automated biomarker analysis and personalized treatment recommendations",
                "expected_outcomes": ["50% faster biomarker analysis", "30% improvement in treatment personalization", "40% reduction in analysis cost"],
                "buying_triggers": ["Increasing biomarker complexity", "Personalized treatment demand", "Analysis cost pressures"],
                "discovery_questions": ["What biomarker analysis tools do you use?", "How long does personalized analysis take?", "What are your biggest personalization challenges?"],
                "risks_counters": ["Clinical validation: *Collaboration with clinical teams*", "Data complexity: *Automated data processing*"]
            },
            
            # Research/Analytics Templates
            "O-TEXT-MINING-RESEARCH": {
                "base_pain": "Manual literature review and fragmented research insights",
                "base_solve": "Advanced text mining platform automating literature analysis and research insights extraction",
                "expected_outcomes": ["75% faster literature review", "60% improvement in research insights", "Automated competitive intelligence"],
                "buying_triggers": ["Increasing publication volumes", "Manual research bottlenecks", "Need for competitive intelligence"],
                "discovery_questions": ["How long does literature review typically take?", "What research tools do you currently use?", "What are your biggest research bottlenecks?"],
                "risks_counters": ["Data accuracy: *Multi-source validation*", "Language complexity: *Multi-language processing*"]
            },
            
            "O-LAB-INFORMATICS": {
                "base_pain": "Fragmented lab data management and manual data processing",
                "base_solve": "Integrated laboratory informatics platform with automated data workflows and intelligent analytics",
                "expected_outcomes": ["60% reduction in data processing time", "40% improvement in lab efficiency", "Seamless data integration"],
                "buying_triggers": ["Increasing lab complexity", "Manual data processes", "Integration challenges"],
                "discovery_questions": ["What lab systems do you currently use?", "How much time is spent on manual data entry?", "What are your biggest integration challenges?"],
                "risks_counters": ["System integration: *Gradual integration approach*", "Staff training: *Comprehensive user training*"]
            },
            
            "O-PATENT-ANALYTICS": {
                "base_pain": "Manual patent analysis and fragmented intellectual property insights",
                "base_solve": "AI-powered patent intelligence platform with automated patent analysis and competitive intelligence",
                "expected_outcomes": ["70% faster patent analysis", "50% improvement in IP insights", "Automated competitive monitoring"],
                "buying_triggers": ["Increasing patent volumes", "Manual IP analysis bottlenecks", "Competitive intelligence needs"],
                "discovery_questions": ["How do you currently analyze patents?", "What IP analysis tools do you use?", "What are your biggest IP challenges?"],
                "risks_counters": ["Data accuracy: *Multi-source patent validation*", "Analysis complexity: *Automated pattern recognition*"]
            },
            
            "O-RESEARCH-ANALYTICS": {
                "base_pain": "Fragmented research analytics and manual data processing workflows",
                "base_solve": "Integrated research analytics platform with automated data processing and advanced analytics capabilities",
                "expected_outcomes": ["65% reduction in analytics processing time", "45% improvement in research insights", "Automated report generation"],
                "buying_triggers": ["Increasing research data volumes", "Manual analytics bottlenecks", "Need for real-time insights"],
                "discovery_questions": ["What analytics tools do you currently use?", "How long does data analysis typically take?", "What are your biggest analytics challenges?"],
                "risks_counters": ["Data integration: *Automated data connectors*", "Analytics complexity: *User-friendly dashboards*"]
            },
            
            "O-GENE-SEQUENCING-PLATFORM": {
                "base_pain": "Manual gene sequencing analysis and fragmented genomic data management",
                "base_solve": "Integrated gene sequencing analytics platform with automated genomic data processing and analysis",
                "expected_outcomes": ["80% faster sequencing analysis", "60% improvement in genomic insights", "Automated variant detection"],
                "buying_triggers": ["Increasing sequencing volumes", "Manual genomic analysis", "Need for faster insights"],
                "discovery_questions": ["What sequencing analysis tools do you use?", "How long does genomic analysis take?", "What are your biggest sequencing challenges?"],
                "risks_counters": ["Data complexity: *Automated genomic data processing*", "Analysis accuracy: *Multi-algorithm validation*"]
            }
        }
        
        # Get offer-specific template or create generic one
        template = offer_specific_templates.get(offer_id, {
            "base_pain": f"{offer_name} implementation challenges requiring expertise and optimization",
            "base_solve": f"{offer_name} leveraging Agilisium's proven methodologies and capabilities to address {offer_value_chain.lower()} challenges",
            "expected_outcomes": ["Improved operational efficiency", "Enhanced process visibility", "Reduced implementation risk"],
            "buying_triggers": ["Process optimization needs", "Implementation challenges", "Competitive pressure"],
            "discovery_questions": ["What are your key challenges?", "What tools do you currently use?", "What's your timeline?"],
            "risks_counters": ["Implementation complexity: *Expert guidance and phased approach*", "Integration challenges: *Comprehensive integration planning*"]
        })
        
        # CRITICAL FIX: Only contextualize when offer value chain aligns with persona focus
        # MSL/Commercial offers should NEVER get Research context prefixes
        
        # Define which personas can contextualize each offer type
        persona_offer_alignment = {
            "Research Operations": ["Research", "Clinical"],      # Can contextualize Research/Clinical offers
            "Clinical Operations": ["Clinical", "Research"],       # Can contextualize Clinical/Research offers  
            "Manufacturing Quality": ["Manufacturing"],            # Can contextualize Manufacturing offers
            "Medical Affairs": ["Commercial", "Clinical"],        # Can contextualize Commercial/Clinical offers
            "Medical Affairs & Field Medical": ["Commercial"]     # Can contextualize Commercial offers only
        }
        
        # Check if persona can contextualize this offer's value chain
        can_contextualize = persona_offer_alignment.get(persona_type, [])
        offer_value_chain_match = offer_value_chain in can_contextualize
        
        # Persona contextualizers (only apply when aligned)
        persona_contextualizers = {
            "Research Operations": {
                "pain_prefix": "Research coordination challenges:",
                "solve_context": " for accelerated research insights"
            },
            "Clinical Operations": {
                "pain_prefix": "Clinical process challenges:", 
                "solve_context": " for clinical excellence"
            },
            "Manufacturing Quality": {
                "pain_prefix": "Quality management challenges:",
                "solve_context": " for quality excellence"
            },
            "Medical Affairs": {
                "pain_prefix": "Medical intelligence challenges:",
                "solve_context": " for medical excellence"
            },
            "Medical Affairs & Field Medical": {
                "pain_prefix": "Field medical challenges:",
                "solve_context": " for MSL excellence"
            }
        }
        
        # Apply contextualization ONLY when persona-offer alignment matches
        if offer_value_chain_match and persona_type in persona_contextualizers:
            contextualizer = persona_contextualizers[persona_type]
            contextual_pain = contextualizer["pain_prefix"] + " " + template["base_pain"] if contextualizer["pain_prefix"] else template["base_pain"]
            contextual_solve = template["base_solve"] + contextualizer["solve_context"]
        else:
            # No contextualization - keep pure offer content (MSL stays MSL, Research stays Research)
            contextual_pain = template["base_pain"]
            contextual_solve = template["base_solve"]
        
        return {
            "offer_name": offer_name,
            "pain": contextual_pain,
            "ags_solve": contextual_solve,
            "expected_outcomes": template["expected_outcomes"],
            "buying_triggers": template["buying_triggers"],
            "discovery_questions": template["discovery_questions"],
            "plan_build_run": f"{offer_practice} Excellence Initiative",
            "risks_counters": template["risks_counters"]
        }
    
    def _compose_ags_solve_narrative(self, offer, playbook, selection) -> str:
        """Compose AGS solve narrative from offer-specific opportunity"""
        opportunity = self._get_offer_specific_opportunity(offer, selection)
        return opportunity["ags_solve"]
    
    def _apply_redaction(self, oql_row: Dict[str, Any]) -> Dict[str, Any]:
            """Apply redaction to OQL row"""
            redacted_row = {}
            
            for key, value in oql_row.items():
                if isinstance(value, str):
                    redacted_row[key] = self.validator.redact_client_names(value)
                elif isinstance(value, list) and all(isinstance(item, str) for item in value):
                    redacted_row[key] = [self.validator.redact_client_names(item) for item in value]
                else:
                    redacted_row[key] = value
            
            return redacted_row
    
    def validate_composed_rows(self, rows: List[Dict[str, Any]]) -> bool:
        """Validate composed rows meet requirements"""
        if not rows:
            return False
        
        for row in rows:
            # Check required fields
            required_fields = [
                "offer_id", "offer_name", "pain", "ags_solve", 
                "plan_build_run", "expected_outcomes", "sources"
            ]
            
            for field in required_fields:
                if field not in row or not row[field]:
                    print(f"❌ Missing required field {field} in row")
                    return False
            
            # Check sources have content
            if not row["sources"]:
                print(f"❌ Row missing sources")
                return False
            
            # Check expected_outcomes is list
            if not isinstance(row["expected_outcomes"], list):
                print(f"❌ expected_outcomes must be list")
                return False
        
        print(f"✅ Validated {len(rows)} OQL rows")
        return True