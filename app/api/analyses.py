from typing import Annotated
from fastapi import APIRouter, HTTPException, Path, Query, Request, status
from app import config
from app.models import AnalysisCreated, AnalysisDetails, AnalysisInput, AnalysisPage
from app.services import analysis


router = APIRouter(prefix="/analyses", tags=["analyses"])

AnalysisId = Annotated[int, Path(ge=1, le=config.MAX_ANALYSIS_ID)]
AfterId = Annotated[int, Query(ge=0, le=config.MAX_ANALYSIS_ID)]
PageLimit = Annotated[int, Query(ge=1, le=config.MAX_PAGE_SIZE)]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_analysis(body: AnalysisInput, request: Request) -> AnalysisCreated:
    
    try:
        
        analysis_id = analysis.run_analysis(request.app.state.dsn, body.threshold)
        
    except analysis.AnalysisFailed as error:
        
        detail = {"analysis_id": error.analysis_id, "message": config.ANALYSIS_FAILURE_MESSAGE}
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail) from error

    return AnalysisCreated(id=analysis_id, status=config.SUCCEEDED)


@router.get("")
def list_analyses(request: Request, after_id: AfterId = 0, limit: PageLimit = config.DEFAULT_PAGE_SIZE) -> AnalysisPage:
    
    items, next_after_id = analysis.list_analyses(request.app.state.dsn, after_id, limit)
    
    return AnalysisPage(items=items, next_after_id=next_after_id)


@router.get("/{analysis_id}", response_model_exclude_none=True)
def get_analysis(analysis_id: AnalysisId, request: Request) -> AnalysisDetails:
    
    result = analysis.get_analysis(request.app.state.dsn, analysis_id)

    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=config.ANALYSIS_NOT_FOUND)

    return AnalysisDetails.model_validate(result)