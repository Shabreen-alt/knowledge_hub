from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from ai_processor import ContentTransformer
from dotenv import load_dotenv
import os
import uvicorn
from fastapi.middleware.cors import CORSMiddleware

load_dotenv(override=True)
app = FastAPI()

# Enable CORS for local frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

transformer = ContentTransformer(os.getenv("GEMINI_API_KEY"))

class IngestionRequest(BaseModel):
    text: str
    title: str = "New Article"

@app.post("/analyze")
async def analyze_article(req: IngestionRequest):
    try:
        # 1. Extract Metadata
        metadata = transformer.extract_metadata(req.text)
        
        # 2. Transform Content (Simple English + Telugu)
        transformed = transformer.transform_content(req.title or "Article", req.text)
        
        return {
            "metadata": metadata,
            "transformed": transformed
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)
