"""
Dynamic LLM-based content generation for roles, opportunities, and OQL content
"""

import json
import random
import asyncio
import logging
from typing import List, Dict, Any, Optional
import os

from llm_service import LLMService, LLMConfig

class DynamicContentGenerator:
    def __init__(self, use_llm: bool = True, llm_config: LLMConfig = None):
        self.logger = logging.getLogger(__name__)
        
        # Initialize LLM service
        if use_llm:
            self.llm_service = LLMService(llm_config or LLMConfig())
            self.use_llm = self.llm_service.is_available()
            if self.use_llm:
                self.logger.info("LLM service initialized successfully")
            else:
                self.logger.warning("LLM service not available, using template fallback")
        else:
            self.llm_service = None
            self.use_llm = False
            self.logger.info("LLM disabled, using template-based generation")
        
    async def generate_unique_roles(self, persona_type: str, division: str, value_chain: str, count: int = 4) -> List[Dict[str, str]]:
        """Generate multiple unique roles for a persona type"""
        
        # Try LLM generation first
        if self.use_llm:
            try:
                self.logger.info(f"Generating {count} roles using LLM for {persona_type}")
                llm_roles = await self.llm_service.generate_role_content(persona_type, division, value_chain, count)
                if llm_roles:
                    self.logger.info(f"Generated {len(llm_roles)} roles using LLM")
                    return llm_roles
            except Exception as e:
                self.logger.warning(f"LLM role generation failed: {e}, falling back to templates")
        
        # Fallback to template-based generation
        self.logger.info(f"Using template-based role generation for {persona_type}")
        return self._generate_template_roles(persona_type, division, value_chain, count)
    
    def _generate_template_roles(self, persona_type: str, division: str, value_chain: str, count: int = 4) -> List[Dict[str, str]]:
        """Generate roles using predefined templates (fallback method)"""
        
        # Define role templates based on persona type and division
        role_templates = {
            # Business Clinical Roles
            "Clinical Operations": [
                "Clinical Operations Director", "Clinical Trial Manager", "Clinical Protocol Specialist", 
                "Site Management Lead", "Clinical Data Operations Manager", "Clinical Project Coordinator",
                "Site Activation Manager", "Clinical Compliance Officer", "Patient Enrollment Specialist"
            ],
            "Medical Affairs": [
                "Medical Director", "Medical Science Liaison", "Medical Information Manager",
                "Clinical Communications Lead", "Medical Review Officer", "Field Medical Advisor",
                "Medical Affairs Manager", "Medical Writing Specialist", "Clinical Educator"
            ],
            "Patient Operations": [
                "Patient Operations Director", "Patient Engagement Manager", "Patient Services Coordinator",
                "Patient Support Specialist", "Patient Experience Lead", "Patient Programs Manager",
                "Patient Advocacy Coordinator", "Patient Retention Specialist", "Patient Care Manager"
            ],
            
            # Business Research Roles
            "Research Operations": [
                "Research Director", "Research Operations Manager", "Research Program Lead",
                "Scientific Project Manager", "Research Coordination Specialist", "Research Compliance Officer",
                "Research Portfolio Manager", "Scientific Communications Lead", "Research Strategy Manager"
            ],
            "Drug Discovery": [
                "Drug Discovery Director", "Lead Discovery Scientist", "Target Identification Manager",
                "Preclinical Development Lead", "Compound Screening Manager", "Pharmacology Research Lead",
                "Discovery Biology Manager", "Drug Safety Assessment Lead", "Discovery Informatics Manager"
            ],
            "Clinical Development": [
                "Clinical Development Director", "Clinical Development Manager", "Protocol Development Lead",
                "Clinical Study Manager", "Development Strategy Lead", "Clinical Operations Manager",
                "Clinical Development Scientist", "Program Development Manager", "Clinical Development Coordinator"
            ],
            
            # Business Manufacturing Roles
            "Manufacturing Quality": [
                "Manufacturing Quality Director", "Quality Control Manager", "Quality Assurance Lead",
                "Manufacturing Compliance Officer", "Quality Systems Manager", "Process Quality Engineer",
                "Quality Validation Manager", "Manufacturing Quality Technician", "Quality Training Manager"
            ],
            "Manufacturing Operations": [
                "Manufacturing Operations Director", "Production Manager", "Manufacturing Engineer",
                "Operations Excellence Lead", "Plant Operations Manager", "Manufacturing Supervisor",
                "Process Improvement Manager", "Manufacturing Coordinator", "Operations Planning Manager"
            ],
            "Supply Chain": [
                "Supply Chain Director", "Supply Chain Manager", "Procurement Manager",
                "Logistics Coordinator", "Supply Planning Manager", "Vendor Management Lead",
                "Inventory Control Manager", "Supply Chain Analyst", "Distribution Manager"
            ],
            
            # Business Commercial Roles
            "Sales & Marketing": [
                "Sales Director", "Marketing Director", "Commercial Manager", "Sales Operations Lead",
                "Marketing Strategy Manager", "Commercial Excellence Manager", "Sales Performance Manager",
                "Market Access Manager", "Commercial Analytics Lead"
            ],
            "Market Access": [
                "Market Access Director", "Payer Strategy Manager", "Pricing Manager",
                "Health Economics Manager", "Market Access Coordinator", "Reimbursement Manager",
                "Health Policy Manager", "Market Access Analyst", "Payer Relations Manager"
            ],
            "Medical Affairs & Field Medical": [
                "MSL Director", "Field Medical Specialist", "Medical Affairs Manager",
                "Field Medical Advisor", "MSL Territory Manager", "Medical Excellence Lead",
                "Field Medical Coordinator", "Medical Affairs Specialist", "Medical Communications Manager"
            ],
            
            # IT Divisional Roles
            "Research IT": [
                "Research IT Manager", "Research Data Architect", "Research System Administrator",
                "Research Security Manager", "Research Platform Engineer", "Research IT Strategy Lead",
                "Research Infrastructure Manager", "Research Analytics Manager", "Research Cloud Engineer"
            ],
            "Data Science": [
                "Data Science Manager", "Machine Learning Engineer", "Data Platform Architect",
                "Analytics Solutions Lead", "Data Engineering Manager", "AI Strategy Lead",
                "Data Science Consultant", "Advanced Analytics Manager", "Data Operations Manager"
            ],
            "Laboratory Information Systems": [
                "Laboratory LIS Manager", "Lab Data Manager", "Laboratory Informatics Specialist",
                "Lab Information Systems Coordinator", "Laboratory Security Manager", "Lab Automation Manager",
                "Laboratory Architecture Lead", "Lab Integration Manager", "Laboratory Operations Manager"
            ],
            "Scientific Computing": [
                "Scientific Computing Manager", "Computational Scientist", "HPC Manager",
                "Scientific Software Engineer", "Research Computing Lead", "Computational Biology Manager",
                "Scientific Infrastructure Manager", "Computational Research Lead", "Scientific Systems Administrator"
            ],
            
            "Clinical IT": [
                "Clinical IT Manager", "Clinical Systems Analyst", "Clinical Data Architect",
                "Clinical Security Manager", "Clinical Integration Manager", "Clinical Platform Engineer",
                "Clinical IT Operations Manager", "Clinical Data Engineer", "Clinical Cloud Specialist"
            ],
            "Manufacturing IT": [
                "Manufacturing IT Manager", "Manufacturing Systems Engineer", "Production IT Lead",
                "Manufacturing Automation Manager", "Manufacturing Security Specialist", "Manufacturing Data Manager",
                "Plant IT Manager", "Manufacturing Integration Engineer", "Manufacturing Cloud Manager"
            ],
            "Commercial IT": [
                "Commercial IT Manager", "Sales Force Manager", "Marketing Technology Lead",
                "Commercial Analytics Engineer", "CRM Manager", "Commercial Integration Specialist",
                "Commercial Data Manager", "Sales Technology Manager", "Commercial Security Lead"
            ],
            "Digital Transformation": [
                "Digital Transformation Manager", "Digital Strategy Lead", "Transformation Architect",
                "Digital Operations Manager", "Innovation Manager", "Digital Platform Lead",
                "Change Management Specialist", "Digital Excellence Manager", "Future Technology Lead"
            ]
        }
        
        # Get templates for this persona type
        templates = role_templates.get(persona_type, [])
        
        if not templates:
            # Generate generic role based on persona type
            templates = [
                f"{persona_type} Director",
                f"{persona_type} Manager", 
                f"{persona_type} Lead",
                f"{persona_type} Specialist"
            ]
        
        # Select unique roles using seeded random for consistency
        seed_value = hash(f"{persona_type}_{division}_{value_chain}")
        random.seed(seed_value)
        selected_roles = random.sample(templates, min(count, len(templates)))
        
        # Generate role IDs and detailed descriptions
        generated_roles = []
        for i, role_name in enumerate(selected_roles):
            role_id = self._generate_role_id(persona_type, role_name, i)
            
            generated_roles.append({
                "role_id": role_id,
                "role_name": role_name,
                "division": division,
                "value_chain": value_chain,
                "persona_type": persona_type,
                "description": self._generate_role_description(role_name, persona_type, division)
            })
        
        return generated_roles
    
    def _generate_role_id(self, persona_type: str, role_name: str, index: int) -> str:
        """Generate unique role ID"""
        # Extract key parts from role name
        parts = role_name.split()
        if len(parts) >= 2:
            prefix = ''.join([part[:3].upper() for part in parts[:2]])
        else:
            prefix = persona_type[:6].upper().replace(' ', '_')
        
        # Add index for uniqueness
        return f"{prefix}_{index+1:02d}"
    
    def _generate_role_description(self, role_name: str, persona_type: str, division: str) -> str:
        """Generate role description"""
        return f"{role_name} responsible for {persona_type.lower()} operations and strategic initiatives within the {division.lower()} division"
    
    async def generate_contextual_opportunities(self, persona_data: Dict[str, str], count: int = 5) -> List[Dict[str, Any]]:
        """Generate multiple contextual opportunities for a stakeholder"""
        
        persona_type = persona_data.get('persona_type', '')
        division = persona_data.get('division', '')
        value_chain = persona_data.get('value_chain', '')
        role_name = persona_data.get('role_name', '')
        
        # Try LLM generation first
        if self.use_llm:
            try:
                self.logger.info(f"Generating {count} opportunities using LLM for {persona_type}")
                # Generate a base opportunity name for LLM context
                base_opportunity = f"{value_chain} Excellence Platform"
                llm_opportunities = await self.llm_service.generate_opportunity_content(persona_data, base_opportunity, count)
                if llm_opportunities:
                    self.logger.info(f"Generated {len(llm_opportunities)} opportunities using LLM")
                    # Convert LLM opportunities to the expected format
                    formatted_opportunities = []
                    for opp in llm_opportunities:
                        formatted_opp = {
                            "offer_id": opp["offer_id"],
                            "offer_name": opp["offer_name"],
                            "description": opp.get("ags_solve", ""),
                            "division": division,
                            "value_chain": value_chain,
                            "persona_type": persona_type,
                            "role_context": role_name,
                            "pain": opp["pain"],
                            "ags_solve": opp["ags_solve"],
                            "expected_outcomes": opp["expected_outcomes"],
                            "buying_triggers": opp["buying_triggers"],
                            "discovery_questions": opp["discovery_questions"],
                            "risks_counters": opp["risks_counters"]
                        }
                        formatted_opportunities.append(formatted_opp)
                    return formatted_opportunities
            except Exception as e:
                self.logger.warning(f"LLM opportunity generation failed: {e}, falling back to templates")
        
        # Fallback to template-based generation
        self.logger.info(f"Using template-based opportunity generation for {persona_type}")
        return self._generate_template_opportunities(persona_data, count)
    
    def _generate_template_opportunities(self, persona_data: Dict[str, str], count: int = 5) -> List[Dict[str, Any]]:
        """Generate opportunities using predefined templates (fallback method)"""
        
        persona_type = persona_data.get('persona_type', '')
        division = persona_data.get('division', '')
        value_chain = persona_data.get('value_chain', '')
        role_name = persona_data.get('role_name', '')
        
        # Define opportunity themes based on persona type and division
        opportunity_themes = {
            # Clinical Opportunities
            "Clinical Operations": [
                ("Clinical Trial Efficiency Platform", "Automated trial management with real-time monitoring"),
                ("Site Optimization Solution", "Intelligent site selection and performance analytics"),
                ("Patient Recruitment Intelligence", "AI-powered patient matching and enrollment"),
                ("Clinical Data Integration Hub", "Unified clinical data management and analytics"),
                ("Regulatory Compliance Automation", "Automated compliance monitoring and reporting")
            ],
            "Medical Affairs": [
                ("Medical Information System", "Intelligent medical content management and distribution"),
                ("HCP Engagement Platform", "Advanced healthcare provider interaction and analytics"),
                ("Clinical Evidence Hub", "Real-time clinical evidence synthesis and sharing"),
                ("Medical Communication Suite", "Automated medical communication and approval workflows"),
                ("Field Medical Intelligence", "Predictive analytics for field medical optimization")
            ],
            "Patient Operations": [
                ("Patient Engagement Platform", "Comprehensive patient onboarding and support"),
                ("Decentralized Trial Management", "Hybrid trial execution and patient management"),
                ("Patient Retention Analytics", "AI-driven patient engagement and retention strategies"),
                ("Patient-Reported Outcomes", "Digital patient data collection and analysis"),
                ("Patient Support Services", "Integrated patient services and communication")
            ],
            
            # Research Opportunities  
            "Research Operations": [
                ("Research Collaboration Platform", "Cross-functional research workflow orchestration"),
                ("Research Data Analytics", "AI-powered research insights and decision support"),
                ("Intellectual Property Management", "Automated IP tracking and portfolio optimization"),
                ("Research Compliance System", "Integrated regulatory and ethical compliance management"),
                ("Scientific Literature Platform", "Intelligent literature review and research discovery")
            ],
            "Drug Discovery": [
                ("Compound Discovery Engine", "AI-driven compound identification and optimization"),
                ("Target Validation Platform", "Biomarker research and target validation analytics"),
                ("Preclinical Development Suite", "Integrated preclinical study management"),
                ("Discovery Analytics Hub", "Advanced analytics for drug discovery optimization"),
                ("Research Informatics Platform", "Scientific computing and data management")
            ],
            "Clinical Development": [
                ("Protocol Design Platform", "AI-assisted clinical protocol development"),
                ("Study Design Optimization", "Intelligent clinical study design and feasibility"),
                ("Development Analytics Suite", "Clinical development performance and insights"),
                ("Trial Simulation Platform", "Predictive modeling for clinical trial outcomes"),
                ("Regulatory Strategy Engine", "Automated regulatory submission and tracking")
            ],
            
            # Manufacturing Opportunities
            "Manufacturing Quality": [
                ("Quality Management System", "Integrated quality control and assurance"),
                ("Manufacturing Excellence Platform", "Process optimization and continuous improvement"),
                ("Compliance Automation", "Automated regulatory compliance and audit readiness"),
                ("Quality Analytics Engine", "Predictive quality analytics and monitoring"),
                ("Documentation Management", "Automated quality documentation and workflows")
            ],
            "Manufacturing Operations": [
                ("Production Optimization", "Intelligent production planning and scheduling"),
                ("Manufacturing Intelligence", "Real-time manufacturing analytics and insights"),
                ("Supply Chain Integration", "End-to-end manufacturing supply chain visibility"),
                ("Operations Excellence Platform", "Manufacturing operations management and optimization"),
                ("Predictive Maintenance", "AI-driven equipment maintenance and reliability")
            ],
            "Supply Chain": [
                ("Supply Chain Visibility", "Real-time supply chain monitoring and optimization"),
                ("Demand Forecasting", "AI-powered demand planning and inventory management"),
                ("Supplier Collaboration Platform", "Integrated supplier relationship management"),
                ("Logistics Optimization", "Intelligent logistics and distribution management"),
                ("Risk Management System", "Supply chain risk assessment and mitigation")
            ],
            
            # Commercial Opportunities
            "Sales & Marketing": [
                ("Commercial Intelligence Platform", "Integrated sales and marketing analytics"),
                ("Customer Engagement Hub", "Advanced customer relationship and engagement"),
                ("Marketing Automation Suite", "Intelligent marketing campaign management"),
                ("Sales Performance Analytics", "Sales optimization and performance management"),
                ("Commercial Excellence Engine", "Commercial operations optimization and insights")
            ],
            "Market Access": [
                ("Payer Intelligence Platform", "Advanced payer analytics and strategy"),
                ("Pricing Optimization Engine", "Dynamic pricing and reimbursement strategy"),
                ("Health Economics Suite", "HEOR modeling and market access analytics"),
                ("Reimbursement Management", "Automated reimbursement tracking and management"),
                ("Market Access Strategy Platform", "Integrated market access planning and execution")
            ],
            "Medical Affairs & Field Medical": [
                ("MSL Optimization Platform", "Field medical team productivity and analytics"),
                ("KOL Engagement Suite", "Advanced key opinion leader management"),
                ("Medical Content Management", "Intelligent medical content creation and distribution"),
                ("Field Medical Analytics", "Real-time field medical performance insights"),
                ("Medical Affairs Intelligence", "Integrated medical affairs operations")
            ],
            
            # IT Opportunities
            "Research IT": [
                ("Research Data Platform", "Unified research data management and collaboration"),
                ("Scientific Computing Infrastructure", "High-performance computing and research analytics"),
                ("Research Security Solutions", "Research data security and compliance management"),
                ("Laboratory Integration Platform", "Laboratory information systems integration"),
                ("Research Cloud Platform", "Cloud-based research computing and collaboration")
            ],
            "Data Science": [
                ("Machine Learning Platform", "Advanced analytics and machine learning infrastructure"),
                ("Data Engineering Suite", "Automated data pipelines and management"),
                ("AI Strategy Platform", "Artificial intelligence strategy and implementation"),
                ("Advanced Analytics Engine", "Predictive analytics and business intelligence"),
                ("Data Governance Framework", "Enterprise data governance and quality management")
            ],
            "Digital Transformation": [
                ("Digital Strategy Platform", "Enterprise digital transformation and strategy"),
                ("Innovation Management System", "Digital innovation and technology adoption"),
                ("Digital Operations Suite", "Digital business operations and automation"),
                ("Future Technology Platform", "Emerging technology assessment and integration"),
                ("Change Management System", "Digital transformation change management")
            ]
        }
        
        # Get themes for this persona type
        themes = opportunity_themes.get(persona_type, [])
        
        if not themes:
            # Generate generic themes
            themes = [
                (f"{value_chain} Optimization Platform", f"Advanced {value_chain.lower()} optimization and analytics"),
                (f"{persona_type} Management System", f"Integrated {persona_type.lower()} management and operations"),
                (f"{division} Intelligence Platform", f"Comprehensive {division.lower()} intelligence and analytics"),
                (f"Strategic {persona_type} Solution", f"Strategic {persona_type.lower()} planning and execution"),
                (f"{value_chain} Excellence Suite", f"{value_chain} operations excellence and automation")
            ]
        
        # Select and enhance opportunities using seeded random for consistency
        seed_value = hash(f"{division}_{value_chain}_{persona_type}")
        random.seed(seed_value)
        selected_themes = random.sample(themes, min(count, len(themes)))
        
        opportunities = []
        for i, (name, description) in enumerate(selected_themes):
            opportunity_id = f"{self._generate_opportunity_id(persona_type, i+1)}"
            
            opportunities.append({
                "offer_id": opportunity_id,
                "offer_name": name,
                "description": description,
                "division": division,
                "value_chain": value_chain,
                "persona_type": persona_type,
                "role_context": role_name,
                "pain": self._generate_contextual_pain(name, persona_type, role_name),
                "ags_solve": self._generate_contextual_solution(name, persona_type, role_name),
                "expected_outcomes": self._generate_outcomes(persona_type, value_chain),
                "buying_triggers": self._generate_buying_triggers(persona_type, value_chain),
                "discovery_questions": self._generate_discovery_questions(persona_type, role_name),
                "risks_counters": self._generate_risks_counters(persona_type, value_chain)
            })
        
        return opportunities
    
    def _generate_opportunity_id(self, persona_type: str, index: int) -> str:
        """Generate opportunity ID"""
        prefix = ''.join([part[:2].upper() for part in persona_type.split()])[:6]
        return f"{prefix}-OPP-{index:02d}"
    
    def _generate_contextual_pain(self, opportunity_name: str, persona_type: str, role_name: str) -> str:
        """Generate contextual pain point"""
        pain_templates = {
            "Clinical Operations": [
                "Manual clinical trial processes creating inefficiencies and delays in patient recruitment",
                "Lack of real-time visibility into clinical trial performance and site activities",
                "Fragmented clinical data management leading to reporting delays and compliance issues",
                "Inefficient site selection and management processes impacting trial timelines",
                "Complex regulatory compliance requirements causing operational bottlenecks"
            ],
            "Research Operations": [
                "Disconnected research workflows leading to collaboration inefficiencies",
                "Limited research data analytics capabilities reducing discovery insights",
                "Manual intellectual property tracking creating compliance vulnerabilities",
                "Fragmented research compliance processes causing delays and risks",
                "Insufficient research collaboration tools limiting cross-functional visibility"
            ],
            "Manufacturing Quality": [
                "Manual quality control processes creating inefficiencies and inconsistencies",
                "Lack of real-time quality monitoring leading to production delays and risks",
                "Complex compliance management processes causing audit preparation challenges",
                "Fragmented quality documentation systems impacting efficiency and accuracy",
                "Reactive quality issue management resulting in costly production impacts"
            ],
            "Medical Affairs": [
                "Manual medical information processes creating response delays and inconsistencies",
                "Limited HCP engagement analytics reducing field medical effectiveness",
                "Fragmented clinical evidence management impacting decision-making speed",
                "Complex medical communication workflows causing approval bottlenecks",
                "Lack of proactive medical insights limiting strategic field medical optimization"
            ],
            "Sales & Marketing": [
                "Disconnected sales and marketing data limiting commercial effectiveness",
                "Manual customer engagement processes creating missed opportunities",
                "Limited commercial analytics capabilities reducing decision-making insight",
                "Fragmented marketing campaign management impacting ROI and performance",
                "Insufficient sales optimization tools limiting territory and quota performance"
            ]
        }
        
        templates = pain_templates.get(persona_type, [
            f"Manual {persona_type.lower()} processes creating operational inefficiencies",
            f"Lack of real-time visibility into {persona_type.lower()} performance",
            f"Fragmented {persona_type.lower()} data management impacting decision-making",
            f"Complex {persona_type.lower()} workflows causing productivity bottlenecks",
            f"Insufficient {persona_type.lower()} automation limiting effectiveness"
        ])
        
        # Use seeded random for consistency
        seed_value = hash(f"{persona_type}_pain_{opportunity_name}")
        random.seed(seed_value)
        return random.choice(templates)
    
    def _generate_contextual_solution(self, opportunity_name: str, persona_type: str, role_name: str) -> str:
        """Generate contextual AGS solution"""
        solution_templates = {
            "Clinical Operations": [
                "AI-powered clinical operations platform automating trial workflows and providing predictive analytics",
                "Intelligent clinical trial management solution with real-time monitoring and optimization",
                "Integrated clinical data platform enabling seamless collaboration and analytics",
                "Automated clinical compliance system with real-time monitoring and reporting",
                "Advanced clinical analytics platform providing actionable insights and predictions"
            ],
            "Research Operations": [
                "Collaborative research platform streamlining workflows and enabling cross-functional insights",
                "Advanced research analytics engine providing machine learning-powered discovery capabilities",
                "Integrated research management suite with automated compliance and workflow tracking",
                "Intelligent research intelligence platform with predictive analytics and optimization",
                "Comprehensive research collaboration hub enabling seamless data sharing and analysis"
            ],
            "Manufacturing Quality": [
                "Intelligent quality management system with automated controls and predictive analytics",
                "Advanced manufacturing excellence platform optimizing processes and ensuring compliance",
                "Comprehensive quality analytics suite providing real-time monitoring and insights",
                "Automated quality compliance system ensuring regulatory readiness and audit success",
                "Integrated quality optimization platform with continuous improvement capabilities"
            ],
            "Medical Affairs": [
                "Advanced medical affairs platform optimizing HCP engagement and information management",
                "Intelligent medical information system with automated distribution and compliance tracking",
                "Comprehensive field medical analytics suite providing strategic insights and optimization",
                "Advanced medical communication platform streamlining approvals and content management",
                "Integrated medical intelligence system enabling proactive insights and strategic planning"
            ],
            "Sales & Marketing": [
                "Comprehensive commercial intelligence platform uniting sales and marketing analytics",
                "Advanced customer engagement hub optimizing interactions and relationship management",
                "Intelligent commercial optimization suite providing strategic insights and predictions",
                "Integrated marketing automation platform streamlining campaigns and measuring performance",
                "Strategic commercial excellence engine enabling optimization and growth initiatives"
            ]
        }
        
        templates = solution_templates.get(persona_type, [
            f"Advanced {persona_type.lower()} platform optimizing operations and enabling strategic insights",
            f"Intelligent {persona_type.lower()} solution providing automation and analytics capabilities",
            f"Comprehensive {persona_type.lower()} suite enabling operational excellence and optimization",
            f"Integrated {persona_type.lower()} platform streamlining workflows and enhancing performance",
            f"Strategic {persona_type.lower()} engine providing optimization and intelligence capabilities"
        ])
        
        # Use seeded random for consistency
        seed_value = hash(f"{persona_type}_solution_{opportunity_name}")
        random.seed(seed_value)
        return random.choice(templates)
    
    def _generate_outcomes(self, persona_type: str, value_chain: str) -> List[str]:
        """Generate expected outcomes"""
        outcome_templates = {
            "Clinical Operations": ["40% reduction in trial setup time", "25% faster patient enrollment", "30% improvement in trial efficiency", "50% reduction in manual reporting"],
            "Research Operations": ["50% faster research collaboration", "40% improvement in discovery insights", "35% reduction in compliance effort", "60% better cross-functional visibility"],
            "Manufacturing Quality": ["30% reduction in quality defects", "50% faster audit preparation", "45% improvement in compliance automation", "25% reduction in quality costs"],
            "Medical Affairs": ["60% faster medical information response", "40% improvement in HCP engagement", "35% increase in field medical effectiveness", "50% reduction in communication approvals"],
            "Sales & Marketing": ["15% increase in sales performance", "30% improvement in marketing ROI", "25% faster customer response", "40% better commercial analytics"],
            "Manufacturing Operations": ["20% improvement in production efficiency", "35% reduction in unplanned downtime", "25% increase in manufacturing throughput", "40% better operational visibility"],
            "Supply Chain": ["30% reduction in inventory costs", "50% decrease in stockouts", "25% improvement in forecast accuracy", "35% better supplier collaboration"]
        }
        
        templates = outcome_templates.get(persona_type, [
            "Improved operational efficiency",
            "Enhanced process visibility", 
            "Reduced manual effort",
            "Better decision-making"
        ])
        
        # Use seeded random for consistency
        seed_value = hash(f"{persona_type}_outcomes_{value_chain}")
        random.seed(seed_value)
        return random.sample(templates, min(4, len(templates)))
    
    def _generate_buying_triggers(self, persona_type: str, value_chain: str) -> List[str]:
        """Generate buying triggers"""
        trigger_templates = {
            "Clinical Operations": ["Delayed trial timelines", "Recruitment challenges", "Regulatory pressure", "Patient enrollment competition"],
            "Research Operations": ["Research timeline pressure", "Data collaboration needs", "Compliance complexity", "Discovery bottlenecks"],
            "Manufacturing Quality": ["Quality deviation increase", "Regulatory inspection pressure", "Audit preparation challenges", "Customer quality demands"],
            "Medical Affairs": ["Regulatory scrutiny", "HCP engagement challenges", "Communication bottlenecks", "Field medical effectiveness needs"],
            "Sales & Marketing": ["Revenue targets pressure", "Market competition", "Customer engagement gaps", "Performance metrics decline"],
            "Manufacturing Operations": ["Production demand increase", "Equipment reliability issues", "Operational visibility needs", "Efficiency optimization pressure"],
            "Supply Chain": ["Supply disruptions", "Inventory cost pressure", "Demand variability", "Supplier relationship complexity"]
        }
        
        templates = trigger_templates.get(persona_type, [
            "Operational efficiency challenges",
            "Competitive pressure",
            "Process optimization needs",
            "Digital transformation requirements"
        ])
        
        return random.sample(templates, min(3, len(templates)))
    
    def _generate_discovery_questions(self, persona_type: str, role_name: str) -> List[str]:
        """Generate discovery questions"""
        question_templates = {
            "Clinical Operations": [
                "What's your current site activation timeline?",
                "How do you currently manage trial performance monitoring?",
                "What patient recruitment challenges do you face?",
                "What clinical data reporting processes are most manual?"
            ],
            "Research Operations": [
                "How do you currently collaborate across research teams?",
                "What research analytics tools do you use?",
                "How do you track intellectual property and compliance?",
                "What research bottlenecks cause the most delays?"
            ],
            "Manufacturing Quality": [
                "What quality control processes are most manual?",
                "How do you currently prepare for audits?",
                "What quality monitoring systems do you have?",
                "What quality documentation challenges do you face?"
            ],
            "Medical Affairs": [
                "How do you currently manage medical information requests?",
                "What HCP engagement metrics do you track?",
                "How long does medical communication approval take?",
                "What field medical productivity challenges exist?"
            ],
            "Sales & Marketing": [
                "What customer engagement metrics do you track?",
                "How do you measure marketing campaign effectiveness?",
                "What sales performance challenges do you have?",
                "What commercial analytics gaps exist?"
            ]
        }
        
        templates = question_templates.get(persona_type, [
            f"What {persona_type.lower()} challenges do you face?",
            f"How do you currently optimize {persona_type.lower()} operations?",
            f"What metrics do you track for {persona_type.lower()} performance?",
            f"What {persona_type.lower()} processes need improvement?"
        ])
        
        return random.sample(templates, min(4, len(templates)))
    
    def _generate_risks_counters(self, persona_type: str, value_chain: str) -> List[str]:
        """Generate risks and counters"""
        risk_templates = {
            "Clinical Operations": [
                "Data integration complexity: *Prebuilt connectors and migration support*",
                "Site adoption challenges: *Comprehensive training and change management*",
                "Regulatory compliance concerns: *Built-in compliance frameworks*",
                "Implementation timeline risks: *Phased deployment with expert guidance*"
            ],
            "Research Operations": [
                "System integration complexity: *Gradual rollout with data translation*",
                "User adoption challenges: *Research-specific training and support*",
                "Data governance concerns: *Automated data quality and governance*",
                "Change management risks: *Collaborative implementation approach*"
            ],
            "Manufacturing Quality": [
                "Production disruption concerns: *Non-disruptive deployment approach*",
                "Staff training requirements: *Comprehensive operator training program*",
                "System compatibility issues: *Integration testing and validation*",
                "Regulatory approval timeline: *Pre-validation and compliance framework*"
            ],
            "Medical Affairs": [
                "Regulatory compliance complexity: *Built-in compliance frameworks*",
                "HCP relationship impact: *Gradual rollout with clinician champions*",
                "Content approval processes: *Automated workflow optimization*",
                "Change management challenges: *Medical affairs-specific training*"
            ],
            "Sales & Marketing": [
                "CRM integration complexity: *Prebuilt CRM connectors*",
                "Sales adoption challenges: *User-friendly interface with training*",
                "Data quality concerns: *Automated data validation and cleansing*",
                "Performance measurement risks: *Gradual implementation with support*"
            ]
        }
        
        templates = risk_templates.get(persona_type, [
            "Implementation complexity: *Phased rollout with expert support*",
            "Change management challenges: *Comprehensive training and transition*",
            "Integration concerns: *Gradual integration with validation*",
            "Adoption risks: *User-friendly design with support*"
        ])
        
        return random.sample(templates, min(3, len(templates)))
