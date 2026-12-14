from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel,Field
from app.services.paper import paper_exists
from app.services.qa import answer_question

app = FastAPI(
    title="Medisync API",
    description="AI-powered disease research platform using RAG and GraphRAG",
    version="0.1.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "Medisync"
    }

class ResearchQuestionRequest(BaseModel):
    question: str = Field(
        min_length=3,
        max_length=1000,
    )
    paper_id: int | None = Field(default=None, gt=0)

@app.post("/api/v1/research/ask")
def ask_research_question(request: ResearchQuestionRequest):

    if request.paper_id is not None:
        if not paper_exists(request.paper_id):
            raise HTTPException(
                status_code=404,
                detail=f"Paper with ID {request.paper_id} not found",
            )

    result = answer_question(
        question=request.question,
        paper_id=request.paper_id,
    )

    return result