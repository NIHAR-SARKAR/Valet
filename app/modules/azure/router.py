"""Azure FastAPI router."""
from typing import Optional
from fastapi import APIRouter, Depends
from app.auth import verify_token
from app.shared.responses import ApiResponse
from . import service
from .models import (
    AzureResourceListResponse,
    AzureCostAnalysisResponse,
    AzureAIDeploymentsResponse,
    AzureBalanceResponse,
    CostQueryRequest,
)

router = APIRouter(prefix="/azure", tags=["azure"])


@router.get("/resources", response_model=ApiResponse[AzureResourceListResponse])
async def get_resources(resource_group: Optional[str] = None, top: int = 100, _token=Depends(verify_token)):
    data = await service.list_resources(resource_group=resource_group, top=top)
    return ApiResponse(success=True, data=data)


@router.get("/cost-analysis", response_model=ApiResponse[AzureCostAnalysisResponse])
async def get_cost_analysis(
    time_period_days: int = 30,
    granularity: str = "Daily",
    _token=Depends(verify_token),
):
    data = await service.cost_analysis(time_period_days=time_period_days, granularity=granularity)
    return ApiResponse(success=True, data=data)


@router.post("/cost-analysis/query", response_model=ApiResponse[AzureCostAnalysisResponse])
async def post_cost_analysis_by_query(payload: CostQueryRequest, _token=Depends(verify_token)):
    data = await service.cost_analysis_by_query(
        query_text=payload.query_text,
        time_period_days=payload.time_period_days,
        granularity=payload.granularity,
    )
    return ApiResponse(success=True, data=data)


@router.get("/ai-deployments", response_model=ApiResponse[AzureAIDeploymentsResponse])
async def get_ai_deployments(_token=Depends(verify_token)):
    data = await service.list_ai_deployments()
    return ApiResponse(success=True, data=data)


@router.get("/balance", response_model=ApiResponse[AzureBalanceResponse])
async def get_balance(_token=Depends(verify_token)):
    data = await service.get_balance_details()
    return ApiResponse(success=True, data=data)
