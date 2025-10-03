"""
LLM Service for generating OQL content using OpenAI and Anthropic APIs
"""

import os
import json
import asyncio
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import logging

try:
    import openai
    from anthropic import Anthropic
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False
    logging.warning("LLM dependencies not installed. Install with: pip install openai anthropic")

@dataclass
class LLMConfig:
    """Configuration for LLM service"""
    provider: str = "openai"  # "openai" or "anthropic"
    model: str = "gpt-4-turbo-preview"
    max_tokens: int = 2000
    temperature: float = 0.7
    timeout: int = 30
    retry_attempts: int = 3
    fallback_to_templates: bool = True

class LLMService:
    """Service for generating content using Large Language Models"""
    
    def __init__(self, config: LLMConfig = None):
        self.config = config or LLMConfig()
        self.logger = logging.getLogger(__name__)
        self.clients_initialized = False
        
        if not LLM_AVAILABLE:
            self.logger.error("LLM dependencies not available")
            return
            
        # Initialize clients only if API keys are available
        try:
            if self.config.provider == "openai" and os.getenv("OPENAI_API_KEY"):
                self.openai_client = openai.AsyncOpenAI(
                    api_key=os.getenv("OPENAI_API_KEY")
                )
                self.clients_initialized = True
            elif self.config.provider == "anthropic" and os.getenv("ANTHROPIC_API_KEY"):
                self.anthropic_client = Anthropic(
                    api_key=os.getenv("ANTHROPIC_API_KEY")
                )
                self.clients_initialized = True
            else:
                self.logger.warning("No API key found for LLM provider, will use template fallback")
        except Exception as e:
            self.logger.warning(f"Failed to initialize LLM clients: {e}")
            self.clients_initialized = False
    
    def is_available(self) -> bool:
        """Check if LLM service is available and configured"""
        if not LLM_AVAILABLE:
            return False
        
        return self.clients_initialized
    
    async def generate_opportunity_content(
        self, 
        persona_data: Dict[str, str], 
        opportunity_name: str,
        count: int = 1
    ) -> List[Dict[str, Any]]:
        """Generate contextual opportunity content using LLM"""
        
        if not self.is_available():
            if self.config.fallback_to_templates:
                self.logger.warning("LLM not available, falling back to templates")
                return []
            else:
                raise Exception("LLM service not available and fallback disabled")
        
        try:
            prompt = self._build_opportunity_prompt(persona_data, opportunity_name, count)
            
            if self.config.provider == "openai":
                response = await self._generate_with_openai(prompt)
            elif self.config.provider == "anthropic":
                response = await self._generate_with_anthropic(prompt)
            else:
                raise ValueError(f"Unsupported provider: {self.config.provider}")
            
            return self._parse_opportunity_response(response, count)
            
        except Exception as e:
            self.logger.error(f"LLM generation failed: {e}")
            if self.config.fallback_to_templates:
                self.logger.info("Falling back to template-based generation")
                return []
            else:
                raise
    
    async def generate_role_content(
        self,
        persona_type: str,
        division: str,
        value_chain: str,
        count: int = 4
    ) -> List[Dict[str, str]]:
        """Generate unique roles using LLM"""
        
        if not self.is_available():
            if self.config.fallback_to_templates:
                self.logger.warning("LLM not available, falling back to templates")
                return []
            else:
                raise Exception("LLM service not available and fallback disabled")
        
        try:
            prompt = self._build_role_prompt(persona_type, division, value_chain, count)
            
            if self.config.provider == "openai":
                response = await self._generate_with_openai(prompt)
            elif self.config.provider == "anthropic":
                response = await self._generate_with_anthropic(prompt)
            else:
                raise ValueError(f"Unsupported provider: {self.config.provider}")
            
            return self._parse_role_response(response, count)
            
        except Exception as e:
            self.logger.error(f"LLM role generation failed: {e}")
            if self.config.fallback_to_templates:
                self.logger.info("Falling back to template-based generation")
                return []
            else:
                raise
    
    def _build_opportunity_prompt(self, persona_data: Dict[str, str], opportunity_name: str, count: int) -> str:
        """Build prompt for opportunity generation"""
        
        persona_type = persona_data.get('persona_type', '')
        division = persona_data.get('division', '')
        value_chain = persona_data.get('value_chain', '')
        role_name = persona_data.get('role_name', '')
        
        return f"""
You are an expert pharmaceutical business consultant creating Opportunity Qualification Leads (OQLs) for Agilisium, a leading data and analytics consulting firm.

Context:
- Persona Type: {persona_type}
- Division: {division}
- Value Chain: {value_chain}
- Role: {role_name}
- Opportunity: {opportunity_name}

Generate {count} high-quality, contextual opportunity with the following structure:

For each opportunity, provide:
1. offer_id: A unique identifier (format: {persona_type[:6].upper()}-OPP-XX)
2. offer_name: The opportunity name (should be specific and compelling)
3. pain: A specific pain point this persona faces (1-2 sentences, business-focused)
4. ags_solve: How Agilisium solves this pain (1-2 sentences, solution-focused)
5. expected_outcomes: 3-4 specific, measurable outcomes (use percentages where possible)
6. buying_triggers: 3-4 specific business triggers that would cause this persona to buy
7. discovery_questions: 4-5 specific questions to ask during discovery
8. risks_counters: 3-4 risk/counter pairs in format "Risk: *Counter*"

Requirements:
- Be specific to pharmaceutical industry and {persona_type} role
- Focus on data, analytics, and technology solutions
- Include measurable business outcomes
- Make content realistic and actionable
- Ensure compliance with pharmaceutical regulations
- Use industry-appropriate terminology

Return ONLY a valid JSON array with {count} opportunity objects. No other text.
"""
    
    def _build_role_prompt(self, persona_type: str, division: str, value_chain: str, count: int) -> str:
        """Build prompt for role generation"""
        
        return f"""
You are an expert in pharmaceutical industry organizational structures.

Generate {count} unique, realistic job roles for:
- Persona Type: {persona_type}
- Division: {division}
- Value Chain: {value_chain}

For each role, provide:
1. role_id: Unique identifier (format: [PREFIX]_XX)
2. role_name: Specific job title
3. division: {division}
4. value_chain: {value_chain}
5. persona_type: {persona_type}
6. description: 1-2 sentence description of responsibilities

Requirements:
- Roles should be specific to pharmaceutical industry
- Include both senior and mid-level positions
- Make titles realistic and commonly used
- Focus on {value_chain} operations
- Ensure variety in seniority levels

Return ONLY a valid JSON array with {count} role objects. No other text.
"""
    
    async def _generate_with_openai(self, prompt: str) -> str:
        """Generate content using OpenAI API"""
        
        for attempt in range(self.config.retry_attempts):
            try:
                response = await asyncio.wait_for(
                    self.openai_client.chat.completions.create(
                        model=self.config.model,
                        messages=[
                            {"role": "system", "content": "You are a pharmaceutical industry expert and business consultant."},
                            {"role": "user", "content": prompt}
                        ],
                        max_tokens=self.config.max_tokens,
                        temperature=self.config.temperature
                    ),
                    timeout=self.config.timeout
                )
                
                return response.choices[0].message.content
                
            except asyncio.TimeoutError:
                self.logger.warning(f"OpenAI request timeout (attempt {attempt + 1})")
                if attempt == self.config.retry_attempts - 1:
                    raise Exception("OpenAI request timed out after all retry attempts")
            except Exception as e:
                self.logger.warning(f"OpenAI request failed (attempt {attempt + 1}): {e}")
                if attempt == self.config.retry_attempts - 1:
                    raise
    
    async def _generate_with_anthropic(self, prompt: str) -> str:
        """Generate content using Anthropic API"""
        
        for attempt in range(self.config.retry_attempts):
            try:
                response = await asyncio.wait_for(
                    asyncio.to_thread(
                        self.anthropic_client.messages.create,
                        model=self.config.model,
                        max_tokens=self.config.max_tokens,
                        temperature=self.config.temperature,
                        messages=[{"role": "user", "content": prompt}]
                    ),
                    timeout=self.config.timeout
                )
                
                return response.content[0].text
                
            except asyncio.TimeoutError:
                self.logger.warning(f"Anthropic request timeout (attempt {attempt + 1})")
                if attempt == self.config.retry_attempts - 1:
                    raise Exception("Anthropic request timed out after all retry attempts")
            except Exception as e:
                self.logger.warning(f"Anthropic request failed (attempt {attempt + 1}): {e}")
                if attempt == self.config.retry_attempts - 1:
                    raise
    
    def _parse_opportunity_response(self, response: str, expected_count: int) -> List[Dict[str, Any]]:
        """Parse LLM response into opportunity objects"""
        
        try:
            # Clean response and extract JSON
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.endswith("```"):
                response = response[:-3]
            response = response.strip()
            
            opportunities = json.loads(response)
            
            if not isinstance(opportunities, list):
                opportunities = [opportunities]
            
            # Validate and clean opportunities
            validated_opportunities = []
            for opp in opportunities[:expected_count]:
                if self._validate_opportunity(opp):
                    validated_opportunities.append(self._clean_opportunity(opp))
            
            return validated_opportunities
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse LLM response as JSON: {e}")
            self.logger.error(f"Response was: {response[:500]}...")
            raise Exception("Invalid JSON response from LLM")
    
    def _parse_role_response(self, response: str, expected_count: int) -> List[Dict[str, str]]:
        """Parse LLM response into role objects"""
        
        try:
            # Clean response and extract JSON
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.endswith("```"):
                response = response[:-3]
            response = response.strip()
            
            roles = json.loads(response)
            
            if not isinstance(roles, list):
                roles = [roles]
            
            # Validate and clean roles
            validated_roles = []
            for role in roles[:expected_count]:
                if self._validate_role(role):
                    validated_roles.append(self._clean_role(role))
            
            return validated_roles
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse LLM role response as JSON: {e}")
            self.logger.error(f"Response was: {response[:500]}...")
            raise Exception("Invalid JSON response from LLM")
    
    def _validate_opportunity(self, opp: Dict[str, Any]) -> bool:
        """Validate opportunity object has required fields"""
        required_fields = ["offer_id", "offer_name", "pain", "ags_solve", "expected_outcomes", "buying_triggers", "discovery_questions", "risks_counters"]
        return all(field in opp and opp[field] for field in required_fields)
    
    def _validate_role(self, role: Dict[str, Any]) -> bool:
        """Validate role object has required fields"""
        required_fields = ["role_id", "role_name", "division", "value_chain", "persona_type", "description"]
        return all(field in role and role[field] for field in required_fields)
    
    def _clean_opportunity(self, opp: Dict[str, Any]) -> Dict[str, Any]:
        """Clean and standardize opportunity object"""
        return {
            "offer_id": str(opp.get("offer_id", "")).strip(),
            "offer_name": str(opp.get("offer_name", "")).strip(),
            "pain": str(opp.get("pain", "")).strip(),
            "ags_solve": str(opp.get("ags_solve", "")).strip(),
            "expected_outcomes": [str(outcome).strip() for outcome in opp.get("expected_outcomes", [])],
            "buying_triggers": [str(trigger).strip() for trigger in opp.get("buying_triggers", [])],
            "discovery_questions": [str(question).strip() for question in opp.get("discovery_questions", [])],
            "risks_counters": [str(risk_counter).strip() for risk_counter in opp.get("risks_counters", [])]
        }
    
    def _clean_role(self, role: Dict[str, Any]) -> Dict[str, str]:
        """Clean and standardize role object"""
        return {
            "role_id": str(role.get("role_id", "")).strip(),
            "role_name": str(role.get("role_name", "")).strip(),
            "division": str(role.get("division", "")).strip(),
            "value_chain": str(role.get("value_chain", "")).strip(),
            "persona_type": str(role.get("persona_type", "")).strip(),
            "description": str(role.get("description", "")).strip()
        }
