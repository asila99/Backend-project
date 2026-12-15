from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.dependencies import get_current_user, get_optional_user
from app.models import Comment, Post, User
from app.schemas.comment import (
    CommentCreate,
    CommentList,
    CommentListParams,
    CommentRead,
    CommentUpdate,
)
from app.services.comments import (
    InvalidParentError,
    create_comment as create_comment_in_db,
    delete_comment as delete_comment_in_db,
    get_comment,
    list_replies,
    list_root_comments,
)
from app.services.posts import can_view

router = APIRouter(tags=["comments"])


def _get_visible_post(db: Session, post_id: int, user: User | None) -> Post:
    post = db.get(Post, post_id)
    if post is None or not can_view(post, user.id if user else None):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Публикация не найдена")
    return post


def _get_visible_comment(
    db: Session, comment_id: int, user: User | None, *, allow_deleted: bool = False
) -> Comment:
    comment = get_comment(db, comment_id)
    if (
        comment is None
        or not can_view(comment.post, user.id if user else None)
        or (comment.is_deleted and not allow_deleted)
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Комментарий не найден")
    return comment


def _forbidden(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


@router.post(
    "/posts/{post_id}/comments",
    response_model=CommentRead,
    status_code=status.HTTP_201_CREATED,
)
def create_comment(
    post_id: int,
    data: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = _get_visible_post(db, post_id, current_user)
    try:
        comment = create_comment_in_db(
            db,
            post=post,
            author_id=current_user.id,
            text=data.text,
            parent_id=data.parent_id,
        )
    except InvalidParentError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(e))
    db.commit()
    return get_comment(db, comment.id)


@router.get("/posts/{post_id}/comments", response_model=CommentList)
def get_post_comments(
    post_id: int,
    params: Annotated[CommentListParams, Query()],
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    _get_visible_post(db, post_id, current_user)
    items, total = list_root_comments(db, post_id, params)
    return CommentList(items=items, total=total, limit=params.limit, offset=params.offset)


@router.get("/comments/{comment_id}/replies", response_model=CommentList)
def get_comment_replies(
    comment_id: int,
    params: Annotated[CommentListParams, Query()],
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    _get_visible_comment(db, comment_id, current_user, allow_deleted=True)
    items, total = list_replies(db, comment_id, params)
    return CommentList(items=items, total=total, limit=params.limit, offset=params.offset)


@router.patch("/comments/{comment_id}", response_model=CommentRead)
def update_comment(
    comment_id: int,
    data: CommentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    comment = _get_visible_comment(db, comment_id, current_user)
    if comment.author_id != current_user.id:
        raise _forbidden("Редактировать комментарий может только его автор")
    comment.text = data.text
    db.commit()
    return get_comment(db, comment_id)


@router.delete("/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comment(
    comment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    comment = _get_visible_comment(db, comment_id, current_user)
    if current_user.id not in (comment.author_id, comment.post.author_id):
        raise _forbidden("Удалить комментарий может только его автор или автор публикации")
    delete_comment_in_db(db, comment.id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
