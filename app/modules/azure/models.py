"""Azure module Pydantic models."""
from typing import Any, Optional
from pydantic import BaseModel, Field


class AzureResource(BaseModel):
    id: str
    name: str
    type: str
    location: Optional[str] = None
    resource_group: Optional[str] = Field(None, alias="resourceGroup")
    tags: Optional[dict[str, str]] = None
    sku: Optional[dict[str, Any]] = None
    kind: Optional[str] = None
    managed_by: Optional[str] = Field(None, alias="managedBy")


class AzureResourceListResponse(BaseModel):
    resources: list[AzureResource]
    total_count: int
    next_link: Optional[str] = None


class AzureCostItem(BaseModel):
    cost: float
    currency: str
    date: Optional[str] = None
    resource_group: Optional[str] = None
    resource_type: Optional[str] = None
    tag_name: Optional[str] = None
    tag_value: Optional[str] = None
    service_name: Optional[str] = None
    location: Optional[str] = None


class AzureCostAnalysisResponse(BaseModel):
    items: list[AzureCostItem]
    total_cost: float
    currency: str
    granularity: str = "Daily"
    time_period_start: Optional[str] = None
    time_period_end: Optional[str] = None


class AzureAIDeployment(BaseModel):
    name: str
    model_name: Optional[str] = None
    model_version: Optional[str] = None
    sku_name: Optional[str] = None
    sku_capacity: Optional[int] = None
    provisioning_state: Optional[str] = None
    resource_id: str
    resource_group: Optional[str] = None
    location: Optional[str] = None


class AzureAIDeploymentsResponse(BaseModel):
    deployments: list[AzureAIDeployment]
    total_count: int


class AzureBalanceDetail(BaseModel):
    current_balance: Optional[float] = None
    currency: Optional[str] = None
    billing_period: Optional[str] = None
    last_updated: Optional[str] = None
    budget_amount: Optional[float] = None
    budget_consumed_percent: Optional[float] = None
    note: Optional[str] = None


class AzureBalanceResponse(BaseModel):
    balances: list[AzureBalanceDetail]
    subscription_id: Optional[str] = None


class CostQueryRequest(BaseModel):
    query_text: str = Field(..., description="Natural language or KQL-like query text for cost filtering")
    time_period_days: int = Field(30, ge=1, le=365)
    granularity: str = Field("Daily", pattern="^(Daily|Monthly)$")
