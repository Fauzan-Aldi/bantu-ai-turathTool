from fastapi import FastAPI
import uvicorn
from contextlib import asynccontextmanager
from src.services.agent_factory import AgentService
from src.api.v1_router import create_v1_router
# from agno.tools.mcp import MCPTools # Removed
from fastapi.middleware.cors import CORSMiddleware
from src.config.settings import settings

agent_service = AgentService()


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🚀 Initializing Agents...")
    await agent_service.initialize_agents(
        tavily_api_key=settings.tavily_api_key,  # Add Tavily API key support
    )
    app.state.agent_service = agent_service
    from src.workflows.turath_research_workflow import set_global_agent_service

    set_global_agent_service(agent_service)
    print("✅ Agents Initialized and global service set.")

    initialized_agent_instances = agent_service.get_all_agents()

    v1_api_router = await create_v1_router(
        initialized_agents=initialized_agent_instances,
        agent_service=agent_service,  # Pass agent service to inject into workflows
    )
    app.include_router(v1_api_router)
    print("✅ V1 API Router with Playground included.")

    yield

    print("ℹ️ Application shutdown.")


app = FastAPI(lifespan=lifespan)

# Health check endpoint for Docker
@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "turath-ai-agent"}

origins = [
    "https://app.agno.com",
    "http://localhost",
    "http://localhost:3000",
    "http://localhost:8000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if __name__ == "__main__":
    print("🚀 Starting Turath AI Server with V1 Playground and CORS...")
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True, log_level="info")
