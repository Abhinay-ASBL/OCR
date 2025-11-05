"""
Core OCR Engine using Moondream Station
"""
import moondream as md
from PIL import Image
from pdf2image import convert_from_path
from pathlib import Path
import time
import requests
import base64
import io
import json
import config
import utils


class MoondreamOCR:
    """Moondream OCR Engine using Station (local inference server)"""
    
    def __init__(self, endpoint=None, device=None):
        """
        Initialize the OCR engine
        
        Args:
            endpoint: Moondream Station endpoint URL (uses config default if None)
            device: Deprecated - device is managed by Station
        """
        self.endpoint = endpoint or config.STATION_ENDPOINT
        self.model = None
        
        print(f"🚀 Initializing Moondream OCR with Station...")
        print(f"   Endpoint: {self.endpoint}")
        
        self._connect_to_station()
    
    def _connect_to_station(self):
        """Connect to Moondream Station local server"""
        try:
            print("📡 Connecting to Moondream Station...")
            
            # Check if Station is running
            try:
                response = requests.get(f"{self.endpoint.replace('/v1', '')}/health", timeout=2)
                if response.status_code == 200:
                    print("✅ Station is running!")
                else:
                    raise ConnectionError("Station responded with error")
            except requests.exceptions.RequestException:
                print("⚠️  Could not connect to Moondream Station")
                print("\n💡 Make sure Moondream Station is running:")
                print("   1. Open a terminal/command prompt")
                print("   2. Run: moondream-station")
                print("   3. Wait for it to show 'Service: 🟢 Running'")
                print(f"   4. Verify the port matches: {self.endpoint}")
                raise ConnectionError("Moondream Station is not running")
            
            # Initialize the moondream client
            self.model = md.vl(endpoint=self.endpoint)
            
            print("✅ Connected to Moondream Station successfully!")
            
        except Exception as e:
            print(f"❌ Error connecting to Station: {e}")
            raise
    
    def _query_station_direct(self, image, prompt, debug=False):
        """
        Query Station API directly via HTTP to avoid library wrapper issues
        
        Args:
            image: PIL Image object
            prompt: Text prompt/question
            debug: If True, print full response details
            
        Returns:
            Response text from Station API
        """
        try:
            # Optimize image size to reduce processing time
            max_dimension = 1536  # Reasonable size for OCR
            original_size = image.size
            
            if max(image.size) > max_dimension:
                ratio = max_dimension / max(image.size)
                new_size = tuple(int(dim * ratio) for dim in image.size)
                image = image.resize(new_size, Image.Resampling.LANCZOS)
                if debug:
                    print(f"📐 Resized image: {original_size} → {new_size}")
            
            # Convert PIL Image to base64 with optimized quality
            buffered = io.BytesIO()
            image.save(buffered, format="JPEG", quality=85, optimize=True)
            img_base64 = base64.b64encode(buffered.getvalue()).decode('utf-8')
            
            # Prepare the request payload
            # Station API expects "image_url" (with data URI) and "question"
            payload = {
                "image_url": f"data:image/jpeg;base64,{img_base64}", 
                "question": prompt
            }
            
            if debug:
                print(f"\n🔄 Querying Station API:")
                print(f"   Endpoint: {self.endpoint}/query")
                print(f"   Payload keys: {list(payload.keys())}")
                print(f"   Prompt length: {len(prompt)} characters")
                print(f"   Image base64 length: {len(img_base64)} characters (~{len(img_base64)/1024:.1f} KB)")
                print(f"   Image dimensions: {image.size}")
            
            # Check if Station is responsive before making the query
            try:
                health_check = requests.get(
                    f"{self.endpoint.replace('/v1', '')}/health", 
                    timeout=5
                )
                if health_check.status_code != 200:
                    print("⚠️  Station health check failed - Station may be busy")
            except:
                print("⚠️  Could not verify Station health - proceeding anyway")
            
            # Make the API call with increased timeout
            # Note: Even with our 300s timeout, Station has its own internal timeout
            try:
                if debug:
                    print("⏳ Waiting for Station response (this may take 30-60 seconds)...")
                
                response = requests.post(
                    f"{self.endpoint}/query",
                    json=payload,
                    headers={"Content-Type": "application/json"},
                    timeout=300  # Our client timeout - 5 minutes
                )
                
                # Check response
                if response.status_code == 200:
                    result = response.json()
                    
                    # Print full response for debugging
                    if debug:
                        print(f"\n{'='*60}")
                        print(f"📊 FULL API RESPONSE:")
                        print(f"{'='*60}")
                        print(f"Response Type: {type(result)}")
                        print(f"Response Content:")
                        print(json.dumps(result, indent=2, default=str))
                        print(f"{'='*60}\n")
                    
                    # Station API may return different formats
                    if isinstance(result, dict):
                        # Try various possible keys
                        text = result.get("answer") or result.get("text") or result.get("response") or result.get("output")
                        if text:
                            if debug:
                                print(f"✅ Found text in response: {text[:100]}...")
                            return text
                        # If no text found but we have the dict, try to extract from nested structure
                        if "data" in result:
                            data = result["data"]
                            if isinstance(data, dict):
                                text = data.get("answer") or data.get("text") or data.get("response")
                                if text:
                                    if debug:
                                        print(f"✅ Found text in nested 'data': {text[:100]}...")
                                    return text
                        # Check for error in response
                        if "error" in result:
                            error_msg = result.get("error")
                            status = result.get("status", "unknown")
                            
                            # Provide helpful message for timeout errors
                            if "timeout" in error_msg.lower() or status == "timeout":
                                help_msg = (
                                    f"\n⚠️  Station internal timeout occurred.\n"
                                    f"   Possible solutions:\n"
                                    f"   1. Use a smaller image (current: {image.size})\n"
                                    f"   2. Use a shorter prompt (current: {len(prompt)} chars)\n"
                                    f"   3. Restart Moondream Station\n"
                                    f"   4. Check if Station has sufficient resources (CPU/RAM/GPU)\n"
                                )
                                if debug:
                                    print(help_msg)
                            
                            raise Exception(f"Station API error: {error_msg} (status: {status})")
                        # Print all keys for debugging
                        if debug:
                            print(f"⚠️  Available keys in response: {list(result.keys())}")
                            for key, value in result.items():
                                print(f"   - {key}: {type(value).__name__} = {str(value)[:100] if not isinstance(value, dict) else 'dict'}")
                        # Last resort: return the whole response as string
                        raise Exception(f"Could not extract text from response. Keys available: {list(result.keys())}")
                    elif isinstance(result, str):
                        if debug:
                            print(f"✅ Response is a string: {result[:100]}...")
                        return result
                    else:
                        if debug:
                            print(f"⚠️  Response is unexpected type: {type(result)}")
                        return str(result)
                else:
                    # Print full error response for debugging
                    if debug:
                        print(f"\n{'='*60}")
                        print(f"❌ API ERROR RESPONSE (Status {response.status_code}):")
                        print(f"{'='*60}")
                        try:
                            error_detail = response.json()
                            print(json.dumps(error_detail, indent=2, default=str))
                        except:
                            print(f"Raw response: {response.text}")
                        print(f"{'='*60}\n")
                    
                    error_msg = f"Station API returned status {response.status_code}"
                    try:
                        error_detail = response.json()
                        error_msg += f": {error_detail}"
                    except:
                        error_msg += f": {response.text}"
                    raise Exception(error_msg)
                    
            except requests.exceptions.Timeout:
                raise Exception("Request timed out. Station may be processing a complex request or is overloaded. Try again or increase timeout.")
            except requests.exceptions.RequestException as e:
                raise Exception(f"Failed to connect to Station API: {e}")
            except Exception as e:
                if "Station API error" in str(e) or "Could not extract text" in str(e):
                    raise
                raise Exception(f"Error querying Station API: {e}")
                
        except Exception as e:
            raise Exception(f"Error querying Station API: {e}")
    
    def extract_from_image(self, image_path, prompt=None, preprocess=True):
        """
        Extract text from a single image
        
        Args:
            image_path: Path to image file
            prompt: Custom prompt for OCR (uses default if None)
            preprocess: Whether to preprocess the image
        
        Returns:
            Dictionary with extracted text and metadata
        """
        start_time = time.time()
        
        # Load and preprocess image
        if preprocess:
            image = utils.preprocess_image(image_path)
        else:
            image = Image.open(image_path)
        
        # Use default prompt if none provided
        if prompt is None:
            prompt = config.PROMPTS['default']
        
        # Extract text using Moondream Station
        text = ""
        try:
            # First try using the library wrapper
            try:
                result = self.model.query(image, prompt)
                
                # Print full response for debugging
                print(f"📊 Full response from model: {result}")
                print(f"📊 Response type: {type(result)}")
                if isinstance(result, dict):
                    print(f"📊 Response keys: {list(result.keys())}")
                
                # Extract the answer from the result dictionary
                if isinstance(result, dict) and "answer" in result:
                    text = result["answer"]
                elif isinstance(result, dict):
                    # Fallback: try other possible keys
                    text = result.get("text") or result.get("response") or result.get("output", "")
                    if not text:
                        # Try to find any string value
                        for key, value in result.items():
                            if isinstance(value, str) and value:
                                text = value
                                print(f"   Using key '{key}' for text")
                                break
                elif isinstance(result, str):
                    text = result
                else:
                    text = str(result) if result else ""
                    
            except Exception as e:
                # Library wrapper failed - catch ALL exceptions and print details
                print(f"⚠️  Library wrapper failed with {type(e).__name__}: {e}")
                print("🔄 Attempting direct API call to inspect full response...")
                # Try direct API call to see what the actual response is
                text = self._query_station_direct(image, prompt, debug=True)
                
        except Exception as e:
            print(f"❌ Error during OCR: {type(e).__name__}: {e}")
            # Try direct API call as last resort
            try:
                print("🔄 Retrying with direct API call...")
                text = self._query_station_direct(image, prompt, debug=True)
            except Exception as e2:
                print(f"❌ Direct API call also failed: {type(e2).__name__}: {e2}")
                import traceback
                traceback.print_exc()
                text = ""
        
        processing_time = time.time() - start_time
        
        return {
            'text': text,
            'image_path': str(image_path),
            'processing_time': processing_time,
            'success': bool(text)
        }
    
    def _check_poppler(self):
        """Check if Poppler is installed and accessible"""
        import shutil
        import os
        poppler_utils = ['pdftoppm', 'pdftocairo']
        for util in poppler_utils:
            if shutil.which(util):
                return True
        return False
    
    def _find_poppler_path(self):
        """Try to find Poppler installation in common locations"""
        import os
        from pathlib import Path
        
        # Check config first
        poppler_path = getattr(config, 'POPPLER_PATH', None)
        if poppler_path and Path(poppler_path).exists():
            return poppler_path
        
        # Common Windows installation locations
        common_paths = [
            r"C:\poppler\Library\bin",
            r"C:\Program Files\poppler\Library\bin",
            r"C:\Program Files (x86)\poppler\Library\bin",
            Path.home() / "poppler" / "Library" / "bin",
            Path.home() / "poppler" / "bin",
            Path.home() / "Downloads" / "Release-25.07.0-0" / "poppler-25.07.0" / "Library" / "bin",
        ]
        
        # Check Downloads folder for any Release-* folders
        downloads = Path.home() / "Downloads"
        if downloads.exists():
            for release_dir in downloads.glob("Release-*"):
                poppler_bin = release_dir / "poppler-*" / "Library" / "bin"
                for bin_path in poppler_bin.parent.glob("poppler-*/Library/bin"):
                    if bin_path.exists():
                        common_paths.append(bin_path)
        
        # Also check user's home directory
        home = Path.home()
        for poppler_dir in home.glob("poppler*"):
            bin_path = poppler_dir / "Library" / "bin"
            if bin_path.exists():
                common_paths.append(bin_path)
            bin_path = poppler_dir / "bin"
            if bin_path.exists():
                common_paths.append(bin_path)
        
        # Check if any of these paths contain pdftoppm
        for path in common_paths:
            path = Path(path)
            if path.exists():
                pdftoppm = path / "pdftoppm.exe"
                if pdftoppm.exists():
                    return str(path)
        
        return None
    
    def extract_from_pdf(self, pdf_path, prompt=None, dpi=None, preprocess=True, poppler_path=None):
        """
        Extract text from PDF file
        
        Args:
            pdf_path: Path to PDF file
            prompt: Custom prompt for OCR
            dpi: DPI for PDF to image conversion
            preprocess: Whether to preprocess images
            poppler_path: Optional path to Poppler bin directory (if not in PATH)
        
        Returns:
            List of dictionaries, one per page
        """
        dpi = dpi or config.DEFAULT_DPI
        pdf_path = Path(pdf_path)
        
        # Use config path if not specified
        if poppler_path is None:
            poppler_path = getattr(config, 'POPPLER_PATH', None)
        
        # Try to auto-detect Poppler if not in PATH
        if not self._check_poppler() and poppler_path is None:
            print("🔍 Auto-detecting Poppler installation...")
            detected_path = self._find_poppler_path()
            if detected_path:
                print(f"✅ Found Poppler at: {detected_path}")
                poppler_path = detected_path
            else:
                print("\n" + "="*70)
                print("❌ Poppler not found!")
                print("="*70)
                print("\n📦 PDF conversion requires Poppler to be installed.")
                print("\n🔧 Windows Installation (Quick Setup):")
                print("   1. Download Poppler for Windows:")
                print("      https://github.com/oschwartz10612/poppler-windows/releases/")
                print("      Or: https://blog.alivate.com.au/poppler-windows/")
                print("   2. Extract the ZIP file to a folder (e.g., C:\\poppler)")
                print("   3. EASIEST: Edit config.py and set:")
                print("      POPPLER_PATH = r\"C:\\poppler\\Library\\bin\"")
                print("      (Replace with your actual path)")
                print("   4. Restart the application")
                print("\n🔧 Alternative 1: Add to System PATH:")
                print("   - Right-click 'This PC' > Properties > Advanced System Settings")
                print("   - Click 'Environment Variables' > Edit 'Path'")
                print("   - Add: C:\\poppler\\Library\\bin")
                print("   - Restart terminal")
                print("\n🔧 Alternative 2: Install via Chocolatey:")
                print("   choco install poppler")
                print("\n📖 See INSTALL_POPPLER.md for detailed instructions")
                print("="*70 + "\n")
                return []
        
        print(f"📄 Converting PDF to images (DPI: {dpi})...")
        start_time = time.time()
        
        try:
            # Convert PDF to images
            if poppler_path:
                images = convert_from_path(str(pdf_path), dpi=dpi, poppler_path=poppler_path)
            else:
                images = convert_from_path(str(pdf_path), dpi=dpi)
            print(f"✅ Converted {len(images)} pages in {time.time() - start_time:.1f}s")
        except Exception as e:
            error_msg = str(e)
            print(f"\n❌ Error converting PDF: {error_msg}")
            
            if "poppler" in error_msg.lower() or "PATH" in error_msg:
                print("\n💡 Tip: Make sure Poppler is installed and in your system PATH.")
                print("   Or specify poppler_path parameter when calling extract_from_pdf().")
            
            return []
        
        # Process each page
        results = []
        for i, image in enumerate(images, 1):
            print(f"🔍 Processing page {i}/{len(images)}...", end=' ')
            page_start = time.time()
            
            # Save to temp file
            temp_path = config.TEMP_DIR / f"page_{i}.jpg"
            image.save(temp_path, 'JPEG', quality=95)
            
            # Extract text
            page_result = self.extract_from_image(
                temp_path, 
                prompt=prompt, 
                preprocess=preprocess
            )
            
            page_result['page'] = i
            results.append(page_result)
            
            # Clean up temp file
            temp_path.unlink()
            
            print(f"Done in {time.time() - page_start:.1f}s")
        
        print(f"\n✅ Processed {len(results)} pages in {time.time() - start_time:.1f}s")
        
        return results
    
    def process_file(self, file_path, prompt=None, dpi=None, preprocess=True, poppler_path=None):
        """
        Process any supported file (image or PDF)
        
        Args:
            file_path: Path to file
            prompt: Custom prompt for OCR
            dpi: DPI for PDF conversion
            preprocess: Whether to preprocess
            poppler_path: Optional path to Poppler bin directory
        
        Returns:
            List of page results
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        if not utils.is_supported_file(file_path):
            raise ValueError(f"Unsupported file format: {file_path.suffix}")
        
        print(f"📂 Processing: {file_path.name}")
        
        if utils.is_pdf(file_path):
            results = self.extract_from_pdf(file_path, prompt, dpi, preprocess, poppler_path)
        else:
            result = self.extract_from_image(file_path, prompt, preprocess)
            result['page'] = 1
            results = [result]
        
        return results
    
    def process_batch(self, file_paths, prompt=None, dpi=None, preprocess=True, poppler_path=None):
        """
        Process multiple files
        
        Args:
            file_paths: List of file paths
            prompt: Custom prompt for OCR
            dpi: DPI for PDF conversion
            preprocess: Whether to preprocess
            poppler_path: Optional path to Poppler bin directory
        
        Returns:
            Dictionary mapping file paths to results
        """
        results = {}
        tracker = utils.ProgressTracker(len(file_paths), "Batch Processing")
        
        for file_path in file_paths:
            try:
                file_results = self.process_file(file_path, prompt, dpi, preprocess, poppler_path)
                results[str(file_path)] = {
                    'success': True,
                    'pages': file_results
                }
            except Exception as e:
                results[str(file_path)] = {
                    'success': False,
                    'error': str(e)
                }
            
            tracker.update()
        
        tracker.finish()
        
        return results
    
    def save_results(self, results, output_path=None, output_format=None):
        """
        Save OCR results to file
        
        Args:
            results: Results from process_file or process_batch
            output_path: Output file path (auto-generated if None)
            output_format: Output format ('txt', 'json', 'markdown')
        
        Returns:
            Path to output file
        """
        output_format = output_format or config.DEFAULT_OUTPUT_FORMAT
        
        if not output_path:
            output_path = utils.get_output_path(
                results[0]['image_path'] if isinstance(results, list) else 'output',
                output_format
            )
        
        metadata = utils.create_metadata(
            results[0]['image_path'] if isinstance(results, list) else 'batch',
            'Moondream Station',
            len(results) if isinstance(results, list) else 1
        )
        
        if output_format == 'txt':
            # Combine all text
            if isinstance(results, list):
                text = '\n\n'.join([
                    f"{'='*50}\nPage {r['page']}\n{'='*50}\n{r['text']}"
                    for r in results
                ])
            else:
                text = results['text']
            
            output_path = utils.save_text_output(text, output_path, metadata)
        
        elif output_format == 'json':
            data = {
                'metadata': metadata,
                'results': results
            }
            output_path = utils.save_json_output(data, output_path)
        
        elif output_format == 'markdown':
            output_path = utils.save_markdown_output(results, output_path, metadata)
        
        print(f"💾 Saved results to: {output_path}")
        return output_path


# Convenience function
def create_ocr_engine():
    """Create and return an OCR engine instance"""
    return MoondreamOCR()