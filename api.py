"""FastAPI application for pharmacy fraud detection"""
from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict
from typing import Optional
import logging
from pathlib import Path
import uvicorn

from main import analyze_pharmacy

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Pharmacy Fraud Detection API",   
    description="API for analyzing pharmacies and detecting potential fraud",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

# Setup templates
BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# Mount static files
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

class PharmacyRequest(BaseModel):
    pharmacy_name: str
    pbm_name: Optional[str] = None
    address: Optional[str] = None

    # Pydantic v2+: use model_config with ConfigDict to avoid deprecation warnings
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "pharmacy_name": "CVS Pharmacy",
                "pbm_name": "OptumRx",
                "address": "456 Elm St, Dallas, TX"
            }
        }
    )

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Render the home page with the input form"""
    return templates.TemplateResponse(
        "streetview.html",
        {"request": request}
    )

@app.post("/analyze")
async def analyze(
    request: Request,
    pharmacy_name: str = Form(...),
    pbm_name: Optional[str] = Form(None),
    address: Optional[str] = Form(None)
):
    """Analyze a pharmacy based on provided information"""
    try:
        # Run the analysis
        result = analyze_pharmacy(
            pharmacy_name=pharmacy_name,
            pbm_name=pbm_name if pbm_name else None,
            provided_address=address if address else None
        )
        
        # Return both JSON and HTML response based on accept header
        if "application/json" in request.headers.get("accept", ""):
            return JSONResponse(content=result)
        
        # Prepare data for template
        template_data = {
            "request": request,
            "result": result,
            "pharmacy_name": pharmacy_name,
            "pbm_name": pbm_name,
            "address": address,
            "has_map": bool(result.get("google_map_url")),
            "map_url": result.get("google_map_url", ""),
            "anomaly_level": result["pharmacy_summary"]["anomaly_level"],
            "score": result["pharmacy_summary"]["score"],
            "validation_checks": result.get("validation_checks", {})
        }
        
        return templates.TemplateResponse(
            "result.html",
            template_data
        )
        
    except Exception as e:
        logger.error(f"Analysis failed: {str(e)}")
        return templates.TemplateResponse(
            "error.html",
            {
                "request": request,
                "error_message": f"Analysis failed: {str(e)}"
            },
            status_code=500
        )

@app.post("/api/analyze")
async def analyze_api(request: PharmacyRequest):
    """
    API endpoint for pharmacy analysis
    
    This endpoint takes pharmacy information and returns a detailed analysis including:
    - Pharmacy website validation
    - Address verification
    - Contact information check
    - Risk scoring
    - Google Maps integration
    """
    if not request.pharmacy_name:
        raise HTTPException(status_code=400, detail="Pharmacy name is required")
        
    try:
        result = analyze_pharmacy(
            pharmacy_name=request.pharmacy_name,
            pbm_name=request.pbm_name,
            provided_address=request.address
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)