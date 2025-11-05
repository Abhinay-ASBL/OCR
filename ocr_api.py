#!/usr/bin/env python3
"""
REST API for Moondream OCR using FastAPI
"""
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from typing import Optional, List
import shutil
import uuid
import config
import utils
from ocr_core import MoondreamOCR


# Initialize FastAPI app
app = FastAPI(
    title=config.API_TITLE,
    version=config.API_VERSION,
    description="Extract text from PDFs and images using Moondream 0.5B",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize OCR engine
print("🚀 Initializing Moondream OCR for API...")
ocr = MoondreamOCR()


@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "name": config.API_TITLE,
        "version": config.API_VERSION,
        "status": "running",
        "engine": "Moondream Station",
        "endpoint": config.STATION_ENDPOINT,
        "endpoints": {
            "ocr": "/ocr - Extract text from uploaded file",
            "ocr_url": "/ocr/url - Extract text from URL",
            "health": "/health - Health check",
            "info": "/info - Model information"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "model_loaded": ocr.model is not None}


@app.get("/info")
async def model_info():
    """Get model information"""
    return {
        "engine": "Moondream Station",
        "endpoint": config.STATION_ENDPOINT,
        "supported_formats": {
            "images": config.SUPPORTED_IMAGE_FORMATS,
            "documents": config.SUPPORTED_DOCUMENT_FORMATS
        },
        "document_types": list(config.PROMPTS.keys()),
        "default_dpi": config.DEFAULT_DPI,
        "max_image_size": config.MAX_IMAGE_SIZE
    }


@app.post("/ocr")
async def extract_text(
    file: UploadFile = File(...),
    document_type: str = Form("default"),
    dpi: int = Form(config.DEFAULT_DPI),
    output_format: str = Form("json"),
    preprocess: bool = Form(True)
):
    """
    Extract text from uploaded file
    
    Parameters:
    - file: PDF or image file
    - document_type: Type of document (default, receipt, invoice, etc.)
    - dpi: DPI for PDF conversion
    - output_format: Output format (json, txt, markdown)
    - preprocess: Whether to preprocess images
    
    Returns:
    - JSON with extracted text and metadata
    """
    
    # Validate document type
    if document_type not in config.PROMPTS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid document_type. Must be one of: {list(config.PROMPTS.keys())}"
        )
    
    # Validate output format
    if output_format not in ['json', 'txt', 'markdown']:
        raise HTTPException(
            status_code=400,
            detail="Invalid output_format. Must be: json, txt, or markdown"
        )
    
    # Create temporary file
    temp_id = str(uuid.uuid4())
    file_extension = Path(file.filename).suffix
    temp_path = config.TEMP_DIR / f"{temp_id}{file_extension}"
    
    try:
        # Save uploaded file
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Check if supported
        if not utils.is_supported_file(temp_path):
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file format: {file_extension}"
            )
        
        # Get prompt
        prompt = config.PROMPTS[document_type]
        
        # Process file
        results = ocr.process_file(
            temp_path,
            prompt=prompt,
            dpi=dpi,
            preprocess=preprocess
        )
        
        # Create metadata
        metadata = utils.create_metadata(
            file.filename,
            'Moondream Station',
            len(results) if isinstance(results, list) else 1
        )
        
        # Format response
        if output_format == "json":
            response = {
                "success": True,
                "metadata": metadata,
                "pages": results if isinstance(results, list) else [results]
            }
            return JSONResponse(content=response)
        
        elif output_format == "txt":
            if isinstance(results, list):
                text = '\n\n'.join([
                    f"{'='*50}\nPage {r['page']}\n{'='*50}\n{r['text']}"
                    for r in results
                ])
            else:
                text = results['text']
            
            return {"success": True, "text": text, "metadata": metadata}
        
        elif output_format == "markdown":
            # Save as markdown file and return
            output_path = config.TEMP_DIR / f"{temp_id}_result.md"
            utils.save_markdown_output(
                results if isinstance(results, list) else [results],
                output_path,
                metadata
            )
            
            return FileResponse(
                output_path,
                media_type="text/markdown",
                filename=f"{Path(file.filename).stem}_ocr.md"
            )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
    finally:
        # Clean up temp file
        if temp_path.exists():
            temp_path.unlink()


@app.post("/ocr/batch")
async def extract_text_batch(
    files: List[UploadFile] = File(...),
    document_type: str = Form("default"),
    dpi: int = Form(config.DEFAULT_DPI),
    preprocess: bool = Form(True)
):
    """
    Extract text from multiple files
    
    Parameters:
    - files: List of PDF or image files
    - document_type: Type of documents
    - dpi: DPI for PDF conversion
    - preprocess: Whether to preprocess images
    
    Returns:
    - JSON with results for each file
    """
    if document_type not in config.PROMPTS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid document_type. Must be one of: {list(config.PROMPTS.keys())}"
        )
    
    results = {}
    prompt = config.PROMPTS[document_type]
    
    for file in files:
        temp_id = str(uuid.uuid4())
        file_extension = Path(file.filename).suffix
        temp_path = config.TEMP_DIR / f"{temp_id}{file_extension}"
        
        try:
            # Save uploaded file
            with open(temp_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            
            if not utils.is_supported_file(temp_path):
                results[file.filename] = {
                    "success": False,
                    "error": f"Unsupported file format: {file_extension}"
                }
                continue
            
            # Process file
            file_results = ocr.process_file(
                temp_path,
                prompt=prompt,
                dpi=dpi,
                preprocess=preprocess
            )
            
            results[file.filename] = {
                "success": True,
                "pages": file_results if isinstance(file_results, list) else [file_results]
            }
        
        except Exception as e:
            results[file.filename] = {
                "success": False,
                "error": str(e)
            }
        
        finally:
            if temp_path.exists():
                temp_path.unlink()
    
    return JSONResponse(content={"results": results})


@app.post("/ocr/image")
async def extract_text_from_image(
    file: UploadFile = File(...),
    prompt: Optional[str] = Form(None),
    preprocess: bool = Form(True)
):
    """
    Extract text from image with custom prompt
    
    Parameters:
    - file: Image file
    - prompt: Custom OCR prompt
    - preprocess: Whether to preprocess image
    
    Returns:
    - JSON with extracted text
    """
    temp_id = str(uuid.uuid4())
    file_extension = Path(file.filename).suffix
    temp_path = config.TEMP_DIR / f"{temp_id}{file_extension}"
    
    try:
        # Save uploaded file
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        if not utils.is_image(temp_path):
            raise HTTPException(
                status_code=400,
                detail="Only image files are supported for this endpoint"
            )
        
        # Use default prompt if none provided
        if prompt is None:
            prompt = config.PROMPTS['default']
        
        # Extract text
        result = ocr.extract_from_image(
            temp_path,
            prompt=prompt,
            preprocess=preprocess
        )
        
        return JSONResponse(content={
            "success": True,
            "text": result['text'],
            "processing_time": result['processing_time']
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
    finally:
        if temp_path.exists():
            temp_path.unlink()


def start_api(host=None, port=None, reload=False):
    """Start the API server"""
    import uvicorn
    
    host = host or config.API_HOST
    port = port or config.API_PORT
    
    print("\n" + "="*60)
    print(f"🚀 Starting Moondream OCR API")
    print(f"📡 Server: http://{host}:{port}")
    print(f"📚 Docs: http://{host}:{port}/docs")
    print("="*60 + "\n")
    
    uvicorn.run(
        "ocr_api:app",
        host=host,
        port=port,
        reload=reload
    )


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Launch Moondream OCR API')
    parser.add_argument('--host', default=config.API_HOST, help='Host address')
    parser.add_argument('--port', type=int, default=config.API_PORT, help='Port number')
    parser.add_argument('--reload', action='store_true', help='Auto-reload on code changes')
    
    args = parser.parse_args()
    
    start_api(host=args.host, port=args.port, reload=args.reload)