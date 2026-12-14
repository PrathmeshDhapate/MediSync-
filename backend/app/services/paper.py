from app.database import SessionLocal
from app.models import Paper


def paper_exists(paper_id: int) -> bool:
    with SessionLocal() as db:
        paper = db.get(Paper, paper_id)
        return paper is not None