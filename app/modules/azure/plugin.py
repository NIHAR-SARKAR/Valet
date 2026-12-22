"""Azure plugin registration."""
from typing import Optional

from fastapi import FastAPI
from .router import router
from app.logger import get_logger

logger = get_logger("azure.plugin")


def register(app: FastAPI) -> None:
    app.include_router(router)


def register_mcp(mcp) -> None:
    from . import service

    @mcp.tool()
    async def azure_list_resources(resource_group: str = "", top: int = 100) -> dict:
        """List Azure resources in the subscription or a specific resource group."""
        rg = resource_group if resource_group else None
        return await service.list_resources(resource_group=rg, top=top)

    @mcp.tool()
    async def azure_cost_analysis(time_period_days: int = 30, granularity: str = "Daily",filter_dict: Optional[dict] = None) -> dict:
        """Run Azure Cost Management analysis for the subscription."""
        return await service.cost_analysis(time_period_days=time_period_days, granularity=granularity, filter_dict=filter_dict)

    @mcp.tool()
    async def azure_cost_analysis_by_query(query_text: str, time_period_days: int = 30, granularity: str = "Daily") -> dict:
        """Run Azure cost analysis filtered by a natural-language query text (e.g., "show vm costs")."""
        return await service.cost_analysis_by_query(
            query_text=query_text,
            time_period_days=time_period_days,
            granularity=granularity,
        )

    @mcp.tool()
    async def azure_ai_deployments() -> dict:
        """List Azure OpenAI / Cognitive Services account deployments."""
        return await service.list_ai_deployments()

    @mcp.tool()
    async def azure_balance_details() -> dict:
        """Fetch Azure budget/balance details for the subscription."""
        return await service.get_balance_details()

    @mcp.resource("azure://resources")
    async def azure_resources_resource() -> str:
        """Azure resource list as a text resource."""
        result = await service.list_resources(top=20)
        resources = result.get("resources", [])
        lines = [f"- {r['name']} ({r['type']}) @ {r.get('location', 'N/A')}" for r in resources]
        return "\n".join(lines) if lines else "No resources found."

    @mcp.resource("azure://cost-summary")
    async def azure_cost_summary_resource() -> str:
        """Azure cost summary as a text resource."""
        result = await service.cost_analysis(time_period_days=7, granularity="Daily")
        total = result.get("total_cost", 0.0)
        currency = result.get("currency", "USD")
        items = result.get("items", [])
        lines = [f"Azure Cost (last 7d): {total} {currency}"]
        for i in items[:5]:
            lines.append(f"  {i.get('date', 'N/A')}: {i.get('cost', 0)} {currency} — {i.get('service_name', 'N/A')}")
        return "\n".join(lines)
