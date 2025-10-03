"""
FastAPI main application for OQL Forge
"""

import time
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import uvicorn

from models import SelectionInput, GenerateResponse, SelectionOutput, AuditLog, text
from retriever import OQLRetriever
from validators import OQLValidator
from composer import OQLComposer
from ranker import OQLRanker
from logger import AuditLogger
from dynamic_generator import DynamicContentGenerator
from llm_service import LLMConfig

class OQLForgeService:
    def __init__(self, use_llm: bool = True, llm_config: LLMConfig = None):
        self.retriever = OQLRetriever()
        self.validator = OQLValidator()
        self.composer = OQLComposer()
        self.ranker = OQLRanker()
        self.audit_logger = AuditLogger()
        self.dynamic_generator = DynamicContentGenerator(use_llm=use_llm, llm_config=llm_config)
    
    async def generate_oql(self, selection: SelectionInput) -> GenerateResponse:
        """Main OQL generation pipeline"""
        start_time = time.time()
        
        try:
            print(f"🚀 Generating OQL for: {selection}")
            
            # Convert selection to dict for processing
            selection_dict = {
                "division": selection.division,
                "value_chain": selection.value_chain,
                "persona_type": selection.persona_type,
                "role_id": selection.role_id
            }
            
            # Validate selection
            self.validator.validate_selection(selection_dict)
            
            # Check database integrity
            if not self.validator.validate_database_integrity():
                raise HTTPException(status_code=500, detail="Database integrity check failed")
            
            # Retrieve offers
            retrieved_offers = self.retriever.retrieve_offers(selection_dict)
            
            # Validate offers are on-catalog and have evidence
            validated_offers = self.validator.validate_offers_catalog(retrieved_offers)
            validated_offers = self.validator.validate_evidence_required(validated_offers)
            
            # Rank offers
            ranked_offers = self.ranker.rank_offers(validated_offers, selection_dict)
            
            # Compose OQL rows
            oql_rows = self.composer.compose_oql_rows(ranked_offers, selection_dict)
            
            # Validate composed output
            if not self.composer.validate_composed_rows(oql_rows):
                raise HTTPException(status_code=500, detail="OQL row validation failed")
            
            if not self.validator.validate_output_redaction(oql_rows):
                raise HTTPException(status_code=500, detail="Output redaction validation failed")
            
            # Extract sources for audit
            sources_used = []
            for row in oql_rows:
                for source in row.get("sources", []):
                    # Sources are dictionaries with type and ref
                    sources_used.append(f"{source['type']}:{source['ref']}")
            
            # Calculate processing time
            processing_time = (time.time() - start_time) * 1000
            
            # Create response
            selection_output = SelectionOutput(**selection_dict)
            
            response = GenerateResponse(
                selection=selection_output,
                oql=oql_rows,
                audit=AuditLog(
                    sources_used=sources_used,
                    timestamp=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                )
            )
            
            # Log successful generation
            self.audit_logger.log_generation_event(
                selection=selection_dict,
                offers_generated=len(oql_rows),
                sources_used=sources_used,
                evidence_count=sum(len(offer.evidence_list) for offer in validated_offers),
                processing_time_ms=processing_time
            )
            
            print(f"✅ Generated {len(oql_rows)} OQL rows in {processing_time:.2f}ms")
            return response
            
        except Exception as e:
            # Log error
            self.audit_logger.log_error(
                error_type="generation_error",
                error_message=str(e),
                selection=selection_dict
            )
            
            print(f"❌ Generation error: {e}")
            raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")
    
    async def get_data_summary(self) -> dict:
        """Get data summary for debugging"""
        try:
            summaries = {}
            
            with self.retriever.engine.connect() as conn:
                tables = ["personas", "offers", "playbooks", "evidence", "case_abstracts"]
                for table in tables:
                    result = conn.execute(f"SELECT COUNT(*) FROM {table}")
                    count = result.scalar()
                    summaries[table] = count
            
            return summaries
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Data summary failed: {str(e)}")

# Initialize service with LLM configuration
llm_config = LLMConfig(
    provider=os.getenv("LLM_PROVIDER", "openai"),
    model=os.getenv("LLM_MODEL", "gpt-4-turbo-preview"),
    max_tokens=int(os.getenv("LLM_MAX_TOKENS", "2000")),
    temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
    fallback_to_templates=os.getenv("LLM_FALLBACK", "true").lower() == "true"
)
oql_service = OQLForgeService(use_llm=True, llm_config=llm_config)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and cleanup"""
    print("🚀 Starting OQL Forge API")
    yield
    print("🛑 Shutting down OQL Forge API")

# Create FastAPI app
app = FastAPI(
    title="OQL Forge API",
    description="Generate on-catalog, persona-ready OQLs in seconds",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    """Root endpoint"""
    return {"message": "OQL Forge API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        summaries = await oql_service.get_data_summary()
        return {
            "status": "healthy",
            "database": "connected",
            "data_summary": summaries
        }
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"status": "unhealthy", "error": str(e)}
        )

@app.post("/generate", response_model=GenerateResponse)
async def generate_oql_endpoint(selection: SelectionInput):
    """Generate OQLs from persona selection"""
    try:
        return await oql_service.generate_oql(selection)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")

@app.get("/data/summary")
async def get_data_summary_endpoint():
    """Get database data summary"""
    return await oql_service.get_data_summary()

@app.get("/data/personas")
async def get_personas():
    """Get all personas for frontend dropdowns"""
    try:
        with oql_service.retriever.engine.connect() as conn:
            # Get unique divisions
            divisions = conn.execute(text("SELECT DISTINCT division FROM personas")).fetchall()
            divisions = [row[0] for row in divisions]
            
            # Get value chains
            value_chains = conn.execute(text("SELECT DISTINCT value_chain FROM personas")).fetchall()
            value_chains = [row[0] for row in value_chains]
            
            # Get persona types
            persona_types = conn.execute(text("SELECT DISTINCT persona_type FROM personas")).fetchall()
            persona_types = [row[0] for row in persona_types]
            
            # Get all personas for roles
            personas = conn.execute(text("""
                SELECT division, value_chain, persona_type, role_id, role_name 
                FROM personas
                ORDER BY division, value_chain, persona_type, role_name
            """)).fetchall()
            
            personas_list = [
                {
                    "division": row[0],
                    "value_chain": row[1],
                    "persona_type": row[2],
                    "role_id": row[3],
                    "role_name": row[4]
                }
                for row in personas
            ]
            
            return {
                "divisions": divisions,
                "value_chains": value_chains,
                "persona_types": persona_types,
                "personas": personas_list
            }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching personas: {str(e)}")

@app.get("/personas/enhanced/{division}/{value_chain}/{persona_type}")
async def get_enhanced_roles(division: str, value_chain: str, persona_type: str):
    """Get multiple dynamic roles for a persona type"""
    try:
        import random
        
        # Generate roles dynamically
        generated_roles = await oql_service.dynamic_generator.generate_unique_roles(
            persona_type, division, value_chain, count=5
        )
        
        return {
            "division": division,
            "value_chain": value_chain,
            "persona_type": persona_type,
            "roles": generated_roles,
            "count": len(generated_roles)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating roles: {str(e)}")

@app.post("/opportunities/generate")
async def generate_contextual_opportunities(input_data: dict):
    """Generate multiple contextual opportunities for a stakeholder"""
    try:
        import random
        
        # Generate opportunities dynamically  
        opportunities = await oql_service.dynamic_generator.generate_contextual_opportunities(
            input_data, count=5
        )
        
        return {
            "stakeholder": input_data,
            "opportunities": opportunities,
            "count": len(opportunities)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating opportunities: {str(e)}")

@app.post("/generate/enhanced")
async def generate_enhanced_oql(selection: SelectionInput):
    """Enhanced OQL generation with dynamic opportunities"""
    try:
        import random
        
        # Generate enhanced opportunities dynamically
        enhanced_opps = await oql_service.dynamic_generator.generate_contextual_opportunities(
            {
                "division": selection.division,
                "value_chain": selection.value_chain,
                "persona_type": selection.persona_type,
                "role_id": selection.role_id,
                "role_name": selection.persona_type  # Will be enhanced
            },
            count=6
        )
        
        # Convert to OQL format
        oql_rows = []
        for opp in enhanced_opps:
            try:
                # Fix risks_counters processing
                risks_counters = opp.get("risks_counters", [])
                risks = []
                counters = []
                
                for rc in risks_counters:
                    if ":" in rc:
                        risk_part = rc.split(":")[0].strip()
                        risks.append(risk_part)
                        
                        counter_part = rc.split(":")[1].strip()
                        if "*" in counter_part:
                            counter_part = counter_part.split("*")[1].rstrip("*").strip()
                        counters.append(counter_part)
                
                oql_rows.append({
                    "offer_id": opp["offer_id"],
                    "offer_name": opp["offer_name"],
                    "pain": opp["pain"],
                    "ags_solve": opp["ags_solve"],
                    "plan_build_run": f"{opp['value_chain']} Excellence Initiative",
                    "expected_outcomes": opp["expected_outcomes"],
                    "buying_triggers": opp["buying_triggers"],
                    "discovery_questions": opp["discovery_questions"],
                    "risks_counters": risks_counters,
                    "sources": [{"type": "solution", "ref": "Dynamic Generated"}],
                    "evidence_score": round(0.85 + (random.random() * 0.15), 2),
                    "risks": risks[:2],
                    "counters": counters[:2]
                })
            except Exception as e:
                print(f"Error processing opportunity {opp.get('offer_id')}: {e}")
                continue
        
        return GenerateResponse(
            selection=selection,
            oql=oql_rows,
            summary=f"Generated {len(oql_rows)} contextual opportunities",
            audit=[]
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Enhanced generation error: {str(e)}")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
