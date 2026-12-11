from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.dependencies import get_current_user, get_optional_user
from app.models import Post, User
from app.schemas.post import (
    PostCreate,
    PostList,
    PostListParams,
    PostRead,
    PostUpdate,
    ReactionRequest,
)
from app.services.posts import get_post_with_stats, list_posts, remove_reaction, set_reaction

router = APIRouter(prefix="/posts", tags=["posts"])


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Публикация не найдена")


def _get_visible_post(db: Session, post_id: int, user: User | None) -> Post:
    post = get_post_with_stats(db, post_id, user.id if user else None)
    if post is None:
        raise _not_found()
    if not post.is_public and (user is None or post.author_id != user.id):
        raise _not_found()
    return post


def _get_own_post(db: Session, post_id: int, user: User) -> Post:
    post = _get_visible_post(db, post_id, user)
    if post.author_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Изменять публикацию может только её автор",
        )
    return post


@router.post("", response_model=PostRead, status_code=status.HTTP_201_CREATED)
def create_post(
    data: PostCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = Post(**data.model_dump(), author=current_user)
    db.add(post)
    db.commit()
    return get_post_with_stats(db, post.id, current_user.id)


@router.get("", response_model=PostList)
def get_public_posts(
    params: Annotated[PostListParams, Query()],
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    items, total = list_posts(
        db, params, only_public=True, user_id=current_user.id if current_user else None
    )
    return PostList(items=items, total=total, limit=params.limit, offset=params.offset)


@router.get("/me", response_model=PostList)
def get_my_posts(
    params: Annotated[PostListParams, Query()],
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    params = params.model_copy(update={"author_id": current_user.id})
    items, total = list_posts(db, params, only_public=False, user_id=current_user.id)
    return PostList(items=items, total=total, limit=params.limit, offset=params.offset)


@router.get("/{post_id}", response_model=PostRead)
def get_post(
    post_id: int,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    return _get_visible_post(db, post_id, current_user)


@router.patch("/{post_id}", response_model=PostRead)
def update_post(
    post_id: int,
    data: PostUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = _get_own_post(db, post_id, current_user)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(post, field, value)
    db.commit()
    return get_post_with_stats(db, post_id, current_user.id)


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = _get_own_post(db, post_id, current_user)
    db.delete(post)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/{post_id}/reaction", response_model=PostRead)
def put_reaction(
    post_id: int,
    data: ReactionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_visible_post(db, post_id, current_user)
    set_reaction(db, post_id, current_user.id, data.type)
    db.commit()
    return get_post_with_stats(db, post_id, current_user.id)


@router.delete("/{post_id}/reaction", status_code=status.HTTP_204_NO_CONTENT)
def delete_reaction(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_visible_post(db, post_id, current_user)
    remove_reaction(db, post_id, current_user.id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
