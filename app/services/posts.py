from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, joinedload

from app.models import Post
from app.schemas.post import PostListParams


def list_posts(
    db: Session, params: PostListParams, *, only_public: bool
) -> tuple[list[Post], int]:
    query: Select = select(Post)
    if only_public:
        query = query.where(Post.is_public)
    if params.author_id is not None:
        query = query.where(Post.author_id == params.author_id)
    if params.search:
        query = query.where(Post.title.icontains(params.search, autoescape=True))

    total = db.scalar(select(func.count()).select_from(query.subquery()))

    if params.order == "desc":
        order_by = (Post.created_at.desc(), Post.id.desc())
    else:
        order_by = (Post.created_at.asc(), Post.id.asc())

    items = db.scalars(
        query.options(joinedload(Post.author))
        .order_by(*order_by)
        .limit(params.limit)
        .offset(params.offset)
    ).all()
    return list(items), total
