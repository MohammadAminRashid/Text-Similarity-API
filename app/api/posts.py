from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, Request

from app import config
from app.models import BatchBody, PostFilters, PostPage, PostResponse
from app.services import posts as post_service


router = APIRouter(prefix="/posts", tags=["posts"])
PostId = Annotated[int, Path(ge=1, le=config.MAX_POST_ID)]


@router.post("/batch")
def create_batch(body: BatchBody, request: Request) -> post_service.BatchResult:
    
    records = []

    for record in body.records:
        
        data = record.model_dump()
        new_record = post_service.PostInput(**data)
        records.append(new_record)

    try:
        
        return post_service.save_batch(request.app.state.dsn, records)
    
    except post_service.PostConflict as error:
        
        detail = {"platform": error.platform, "external_id": error.external_id}
        raise HTTPException(status_code=409, detail=detail) from error


@router.get("")
def list_posts(filters: Annotated[PostFilters, Query()], request: Request) -> PostPage:
    
    dsn = request.app.state.dsn
    items, next_after_id = post_service.list_posts(dsn, filters.after_id, filters.limit, filters.platform, filters.since, filters.until)

    posts = [PostResponse.model_validate(item) for item in items]
    
    return PostPage(items=posts, next_after_id=next_after_id)


@router.get("/{post_id}")
def get_post(post_id: PostId, request: Request) -> PostResponse:
    
    row = post_service.get_post(request.app.state.dsn, post_id)

    if row is None:
        raise HTTPException(status_code=404, detail="Post not found")

    return PostResponse.model_validate(row)