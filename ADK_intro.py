import json
import logging
import asyncio
from google.adk.agents import BaseAgent, SequentialAgent
from google.adk.events import Event
from google.genai.types import Part, Content
from google.adk.runners import Runner
from google.adk.artifacts import InMemoryArtifactService
from google.adk.sessions import InMemorySessionService
from google.adk.agents.invocation_context import InvocationContext
from typing import AsyncGenerator

# -------------------- Logging setup --------------------
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# -------------------- Agents --------------------

class DataGeneratorAgent(BaseAgent):
    """Generates sales data and saves to both state and artifacts"""
    
    async def _run_async_impl(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
        # Simulate sales dataset
        dataset = self._simulate_sales()
        
        # Save to state for next agent to use
        ctx.session.state['sales_dataset'] = dataset
        
        # Also save to artifacts for persistence
        part = Part.from_bytes(
            data=json.dumps(dataset).encode("utf-8"), 
            mime_type="application/json"
        )
        version = await ctx.artifact_service.save_artifact(
            app_name=ctx.app_name,
            user_id=ctx.user_id,
            session_id=ctx.session,
            filename="sales_dataset.json",
            artifact=part,
        )
        
        yield Event(
            content=Content(
                role="model",
                parts=[Part.from_text(
                    text=f"DataGenerator: Created {len(dataset)} quarters of data (artifact v{version})"
                )]
            ),
            author=self.name
        )
        logger.info(f"DataGenerator: Dataset created -> {dataset}")
    
    def _simulate_sales(self, quarters=8):
        data = []
        base = 1000
        for q in range(quarters):
            growth = 1 + (0.02 * (q % 4))
            val = int(base * (1 + 0.05 * q) * growth)
            data.append({"quarter": q + 1, "sales": val})
        return data


class DatabaseAgent(BaseAgent):
    """Processes dataset from state and calculates metadata"""
    
    async def _run_async_impl(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
        # Read from state (passed by previous agent)
        dataset = ctx.session.state.get('sales_dataset')
        
        if not dataset:
            yield Event(
                content=Content(
                    role="model",
                    parts=[Part.from_text(text="ERROR: No dataset in state")]
                ),
                author=self.name
            )
            logger.error("DatabaseAgent: No dataset in state")
            return
        
        # Calculate metadata
        total = sum(item["sales"] for item in dataset)
        metadata = {
            "num_records": len(dataset),
            "total_sales": total,
            "avg_sales": total / len(dataset) if dataset else 0
        }
        
        # Save metadata to state for next agent
        ctx.session.state['sales_metadata'] = metadata
        
        # Also save to artifacts
        mpart = Part.from_bytes(
            data=json.dumps(metadata).encode("utf-8"), 
            mime_type="application/json"
        )
        v2 = await ctx.artifact_service.save_artifact(
            app_name=ctx.app_name,
            user_id=ctx.user_id,
            session_id=ctx.session,
            filename="sales_metadata.json",
            artifact=mpart,
        )
        
        yield Event(
            content=Content(
                role="model",
                parts=[Part.from_text(
                    text=f"DatabaseAgent: Processed {len(dataset)} records, total sales: ${total:,}"
                )]
            ),
            author=self.name
        )
        logger.info(f"DatabaseAgent: Metadata calculated -> {metadata}")


class AnalyticsAgent(BaseAgent):
    """Analyzes growth trends from dataset in state"""
    
    async def _run_async_impl(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
        # Read from state
        dataset = ctx.session.state.get('sales_dataset')
        
        if not dataset:
            yield Event(
                content=Content(
                    role="model",
                    parts=[Part.from_text(text="ERROR: No dataset in state")]
                ),
                author=self.name
            )
            logger.error("AnalyticsAgent: No dataset in state")
            return
        
        # Calculate growth
        growth = []
        for i in range(1, len(dataset)):
            prev = dataset[i - 1]["sales"]
            curr = dataset[i]["sales"]
            pct = (curr - prev) / prev * 100 if prev != 0 else 0.0
            growth.append({
                "quarter": dataset[i]["quarter"], 
                "growth_pct": round(pct, 2)
            })
        
        avg_growth = sum(g["growth_pct"] for g in growth) / len(growth) if growth else 0.0
        analysis = {
            "growth": growth, 
            "avg_growth_pct": round(avg_growth, 2)
        }
        
        # Save to state
        ctx.session.state['sales_analysis'] = analysis
        
        # Save to artifacts
        apart = Part.from_bytes(
            data=json.dumps(analysis).encode("utf-8"), 
            mime_type="application/json"
        )
        v3 = await ctx.artifact_service.save_artifact(
            app_name=ctx.app_name,
            user_id=ctx.user_id,
            session_id=ctx.session,
            filename="sales_analysis.json",
            artifact=apart,
        )
        
        yield Event(
            content=Content(
                role="model",
                parts=[Part.from_text(
                    text=f"AnalyticsAgent: Average growth rate: {avg_growth:.2f}% per quarter"
                )]
            ),
            author=self.name
        )
        logger.info(f"AnalyticsAgent: Analysis complete -> avg growth {avg_growth:.2f}%")


# -------------------- Runner --------------------
if __name__ == "__main__":
    artifact_service = InMemoryArtifactService()
    session_service = InMemorySessionService()

    APP_NAME = "sales_pipeline_app"
    USER_ID = "user_001"

    # Create the proper ADK pipeline using SequentialAgent
    sales_pipeline = SequentialAgent(
        name="SalesPipeline",
        sub_agents=[
            DataGeneratorAgent(name="data_generator"),
            DatabaseAgent(name="db_agent"),
            AnalyticsAgent(name="analytics_agent")
        ]
    )

    # Create runner with the pipeline as root agent
    runner = Runner(
        app_name=APP_NAME,
        agent=sales_pipeline,  # Use SequentialAgent as root
        session_service=session_service,
        artifact_service=artifact_service,
    )

    # Create session
    session_obj = asyncio.run(
        session_service.create_session(user_id=USER_ID, app_name=APP_NAME)
    )
    session_id_str = session_obj.id

    # Start pipeline
    initial_content = Content(
        role="user", 
        parts=[Part.from_text(text="Run sales analysis pipeline")]
    )
    
    print("\n" + "="*60)
    print("STARTING SALES ANALYSIS PIPELINE")
    print("="*60 + "\n")
    
    result = runner.run(
        user_id=USER_ID,
        new_message=initial_content,
        session_id=session_id_str,
    )

    for step in result:
        if step.content and step.content.parts:
            text = step.content.parts[0].text if step.content.parts[0].text else ""
            if text:
                print(f"[{step.author}]: {text}")
    
    print("\n" + "="*60)
    print("PIPELINE COMPLETE")
    print("="*60)