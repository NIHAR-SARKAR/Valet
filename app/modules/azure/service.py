"""Azure service layer using official Azure SDKs and REST APIs."""
import os
import asyncio
from datetime import datetime, timedelta
from typing import Any, Optional

from app.config import settings
from app.logger import get_logger
from app.shared.utils import retry

logger = get_logger("azure.service")

# ------------------------------------------------------------------
# Lazy imports to keep startup fast on low-RAM devices
# ------------------------------------------------------------------

def _get_credentials():
    """Return Azure credentials based on config."""
    from azure.identity import ClientSecretCredential, DefaultAzureCredential
    tenant_id = getattr(settings, "azure_tenant_id", None) or os.getenv("AZURE_TENANT_ID")
    client_id = getattr(settings, "azure_client_id", None) or os.getenv("AZURE_CLIENT_ID")
    client_secret = getattr(settings, "azure_client_secret", None) or os.getenv("AZURE_CLIENT_SECRET")
    if tenant_id and client_id and client_secret:
        return ClientSecretCredential(tenant_id=tenant_id, client_id=client_id, client_secret=client_secret)
    return DefaultAzureCredential()


def _get_subscription_id() -> str:
    sid = getattr(settings, "azure_subscription_id", None) or os.getenv("AZURE_SUBSCRIPTION_ID", "")
    if not sid:
        raise RuntimeError("AZURE_SUBSCRIPTION_ID is not configured")
    return sid


# ------------------------------------------------------------------
# 1. Azure Resource List
# ------------------------------------------------------------------

@retry(max_attempts=2, delay=1.0)
async def list_resources(resource_group: Optional[str] = None, top: int = 100) -> dict:
    """List Azure resources under the subscription or a specific resource group."""
    try:
        from azure.mgmt.resource import ResourceManagementClient
        creds = _get_credentials()
        sub_id = _get_subscription_id()
        client = ResourceManagementClient(creds, sub_id)

        loop = asyncio.get_event_loop()
        resources = []

        def _fetch():
            if resource_group:
                pager = client.resources.list_by_resource_group(resource_group, top=top)
            else:
                pager = client.resources.list(top=top)
            for r in pager:
                resources.append({
                    "id": r.id,
                    "name": r.name,
                    "type": r.type,
                    "location": r.location,
                    "resourceGroup": r.id.split("/resourceGroups/")[1].split("/")[0] if "/resourceGroups/" in (r.id or "") else None,
                    "tags": r.tags,
                    "sku": dict(r.sku) if r.sku else None,
                    "kind": r.kind,
                    "managedBy": r.managed_by,
                })
                if len(resources) >= top:
                    break
            return resources

        items = await loop.run_in_executor(None, _fetch)
        return {
            "resources": items,
            "total_count": len(items),
            "next_link": None,
        }
    except Exception as exc:
        logger.error(f"Azure resource list failed: {exc}")
        return {"resources": [], "total_count": 0, "next_link": None, "error": str(exc)}


# ------------------------------------------------------------------
# 2. Azure Cost Analysis
# ------------------------------------------------------------------

def _build_cost_query(time_period_days: int = 30, granularity: str = "Daily", filter_dict: Optional[dict] = None) -> dict:
    end = datetime.utcnow().date()
    start = end - timedelta(days=time_period_days)
    query = {
        "type": "Usage",
        "timeframe": "Custom",
        "timePeriod": {
            "from": start.isoformat(),
            "to": end.isoformat(),
        },
        "dataset": {
            "granularity": granularity,
            "aggregation": {
                "totalCost": {"name": "Cost", "function": "Sum"}
            },
            "grouping": [
                {"type": "Dimension", "name": "ResourceGroup"},
                {"type": "Dimension", "name": "ResourceType"},
                {"type": "Dimension", "name": "ServiceName"},
                {"type": "Dimension", "name": "MeterCategory"},
            ],
        },
    }
    if filter_dict:
        query["dataset"]["filter"] = filter_dict
    return query


@retry(max_attempts=2, delay=1.0)
async def cost_analysis(time_period_days: int = 30, granularity: str = "Daily", filter_dict: Optional[dict] = None) -> dict:
    """Run Azure Cost Management query."""
    try:
        from azure.mgmt.costmanagement import CostManagementClient
        from azure.mgmt.costmanagement.models import QueryDefinition
        creds = _get_credentials()
        sub_id = _get_subscription_id()
        client = CostManagementClient(creds)

        scope = f"/subscriptions/{sub_id}"
        query_payload = _build_cost_query(time_period_days, granularity, filter_dict)

        loop = asyncio.get_event_loop()

        def _fetch():
            result = client.query.usage(scope, QueryDefinition(**query_payload))
            items = []
            total = 0.0
            currency = "USD"
            for row in result.rows or []:
                # Row layout depends on grouping order; defensively parse
                cost_val = 0.0
                date_val = None
                rg = None
                rtype = None
                svc = None
                loc = None
                # The last two columns are usually Cost and Date in CostManagement row format
                if isinstance(row, list) and len(row) >= 2:
                    cost_val = float(row[-2]) if row[-2] else 0.0
                    date_val = str(row[-1]) if row[-1] else None
                    # Heuristic mapping for grouped columns
                    if len(row) >= 6:
                        rg = str(row[0]) if row[0] else None
                        rtype = str(row[1]) if row[1] else None
                        svc = str(row[2]) if row[2] else None
                        loc = str(row[3]) if row[3] else None
                else:
                    continue
                total += cost_val
                items.append({
                    "cost": round(cost_val, 4),
                    "currency": currency,
                    "date": date_val,
                    "resource_group": rg,
                    "resource_type": rtype,
                    "service_name": svc,
                    "location": loc,
                })
            return {
                "items": items,
                "total_cost": round(total, 4),
                "currency": currency,
                "granularity": granularity,
                "time_period_start": query_payload["timePeriod"]["from"],
                "time_period_end": query_payload["timePeriod"]["to"],
            }

        return await loop.run_in_executor(None, _fetch)
    except Exception as exc:
        logger.error(f"Azure cost analysis failed: {exc}")
        return {"items": [], "total_cost": 0.0, "currency": "USD", "granularity": granularity, "error": str(exc)}


# ------------------------------------------------------------------
# 3. Azure Cost Analysis by Query Text
# ------------------------------------------------------------------

def _text_to_filter(query_text: str) -> Optional[dict]:
    """Naive NL-to-filter mapper for demo purposes; extend with LLM if needed."""
    q = query_text.lower()
    filters = []
    # Simple keyword extraction
    if "vm" in q or "virtual machine" in q:
        filters.append({"Dimensions": {"name": "ResourceType", "operator": "In", "values": ["Microsoft.Compute/virtualMachines"]}})
    if "storage" in q:
        filters.append({"Dimensions": {"name": "ResourceType", "operator": "In", "values": ["Microsoft.Storage/storageAccounts"]}})
    if "database" in q or "sql" in q:
        filters.append({"Dimensions": {"name": "ResourceType", "operator": "In", "values": ["Microsoft.Sql/servers", "Microsoft.DocumentDB/databaseAccounts"]}})
    if "ai" in q or "cognitive" in q or "openai" in q:
        filters.append({"Dimensions": {"name": "ResourceType", "operator": "In", "values": ["Microsoft.CognitiveServices/accounts"]}})
    if not filters:
        return None
    if len(filters) == 1:
        return filters[0]
    return {"Or": filters}


async def cost_analysis_by_query(query_text: str, time_period_days: int = 30, granularity: str = "Daily") -> dict:
    """Run cost analysis filtered by a natural-language query text."""
    filter_dict = _text_to_filter(query_text)
    result = await cost_analysis(time_period_days, granularity, filter_dict)
    result["query_text"] = query_text
    result["parsed_filter"] = filter_dict
    return result


# ------------------------------------------------------------------
# 4. Azure AI Deployment Details
# ------------------------------------------------------------------

@retry(max_attempts=2, delay=1.0)
async def list_ai_deployments() -> dict:
    """List Azure OpenAI / Cognitive Services deployments."""
    try:
        from azure.mgmt.cognitiveservices import CognitiveServicesManagementClient
        from azure.mgmt.resource import ResourceManagementClient
        creds = _get_credentials()
        sub_id = _get_subscription_id()
        cog_client = CognitiveServicesManagementClient(creds, sub_id)
        res_client = ResourceManagementClient(creds, sub_id)

        loop = asyncio.get_event_loop()
        deployments = []

        def _fetch():
            # List all Cognitive Services accounts in subscription
            accounts = list(cog_client.accounts.list())
            for acc in accounts:
                rg = acc.id.split("/resourceGroups/")[1].split("/")[0] if "/resourceGroups/" in (acc.id or "") else None
                # List deployments inside this account
                try:
                    depls = list(cog_client.deployments.list(rg, acc.name))
                    for d in depls:
                        model = d.properties.model if hasattr(d.properties, "model") else None
                        deployments.append({
                            "name": d.name,
                            "model_name": getattr(model, "name", None) if model else None,
                            "model_version": getattr(model, "version", None) if model else None,
                            "sku_name": getattr(d.sku, "name", None) if d.sku else None,
                            "sku_capacity": getattr(d.sku, "capacity", None) if d.sku else None,
                            "provisioning_state": getattr(d.properties, "provisioning_state", None) if hasattr(d, "properties") else None,
                            "resource_id": acc.id,
                            "resource_group": rg,
                            "location": acc.location,
                        })
                except Exception as inner:
                    logger.warning(f"Skipping deployments for account {acc.name}: {inner}")
            return deployments

        items = await loop.run_in_executor(None, _fetch)
        return {"deployments": items, "total_count": len(items)}
    except Exception as exc:
        logger.error(f"Azure AI deployment list failed: {exc}")
        return {"deployments": [], "total_count": 0, "error": str(exc)}


# ------------------------------------------------------------------
# 5. Azure Balance Details
# ------------------------------------------------------------------

@retry(max_attempts=2, delay=1.0)
async def get_balance_details() -> dict:
    """Fetch Azure balance / budget details via Cost Management budgets."""
    try:
        from azure.mgmt.costmanagement import CostManagementClient
        from azure.mgmt.costmanagement.models import Budget
        creds = _get_credentials()
        sub_id = _get_subscription_id()
        client = CostManagementClient(creds)

        scope = f"/subscriptions/{sub_id}"
        loop = asyncio.get_event_loop()

        def _fetch():
            budgets = list(client.budgets.list(scope))
            items = []
            for b in budgets:
                current = b.current_spend.amount if (b.current_spend and b.current_spend.amount) else 0.0
                limit = b.amount or 0.0
                pct = round((current / limit) * 100, 2) if limit else None
                items.append({
                    "current_balance": round(limit - current, 2) if limit else None,
                    "currency": b.current_spend.unit if (b.current_spend and b.current_spend.unit) else "USD",
                    "billing_period": b.time_period.start_date if b.time_period else None,
                    "last_updated": b.time_period.end_date if b.time_period else None,
                    "budget_amount": round(limit, 2) if limit else None,
                    "budget_consumed_percent": pct,
                    "note": b.category or None,
                })
            return {"balances": items, "subscription_id": sub_id}

        return await loop.run_in_executor(None, _fetch)
    except Exception as exc:
        logger.error(f"Azure balance details failed: {exc}")
        return {"balances": [], "subscription_id": _get_subscription_id(), "error": str(exc)}
