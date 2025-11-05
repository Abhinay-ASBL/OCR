"""
Utility functions for Moondream OCR Application
"""
import os
import json
from pathlib import Path
from datetime import datetime
from PIL import Image, ImageEnhance, ImageFilter
import config


def preprocess_image(image_path, enhance=True):
    """
    Preprocess image for better OCR results
    
    Args:
        image_path: Path to the image file
        enhance: Whether to apply enhancements
    
    Returns:
        PIL Image object
    """
    img = Image.open(image_path)
    
    if not enhance:
        return img
    
    # Convert to RGB if needed
    if img.mode != 'RGB':
        img = img.convert('RGB')
    
    # Convert to grayscale if configured
    if config.PREPROCESSING['grayscale']:
        img = img.convert('L')
    
    # Enhance contrast
    if config.PREPROCESSING['enhance_contrast']:
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(2.0)
    
    # Sharpen image
    if config.PREPROCESSING['sharpen']:
        img = img.filter(ImageFilter.SHARPEN)
    
    # Denoise
    if config.PREPROCESSING['denoise']:
        img = img.filter(ImageFilter.MedianFilter(size=3))
    
    # Resize if too large
    max_size = config.MAX_IMAGE_SIZE
    if max(img.size) > max_size:
        img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
    
    return img


def is_supported_file(file_path):
    """Check if file format is supported"""
    ext = Path(file_path).suffix.lower()
    return ext in config.SUPPORTED_IMAGE_FORMATS or ext in config.SUPPORTED_DOCUMENT_FORMATS


def is_pdf(file_path):
    """Check if file is a PDF"""
    return Path(file_path).suffix.lower() == '.pdf'


def is_image(file_path):
    """Check if file is an image"""
    return Path(file_path).suffix.lower() in config.SUPPORTED_IMAGE_FORMATS


def get_output_path(input_path, output_format='txt', suffix='_ocr'):
    """
    Generate output file path
    
    Args:
        input_path: Input file path
        output_format: Output format (txt, json, markdown)
        suffix: Suffix to add to filename
    
    Returns:
        Path object for output file
    """
    input_path = Path(input_path)
    output_name = f"{input_path.stem}{suffix}.{output_format}"
    return config.OUTPUT_DIR / output_name


def save_text_output(text, output_path, metadata=None):
    """Save text output to file"""
    output_path = Path(output_path)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        if metadata and config.SAVE_METADATA:
            f.write(f"{'='*60}\n")
            f.write(f"OCR Results - Generated: {metadata.get('timestamp', 'N/A')}\n")
            f.write(f"Model: {metadata.get('model', 'N/A')}\n")
            f.write(f"Input: {metadata.get('input_file', 'N/A')}\n")
            f.write(f"{'='*60}\n\n")
        
        f.write(text)
    
    return output_path


def save_json_output(data, output_path):
    """Save JSON output to file"""
    output_path = Path(output_path)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    return output_path


def save_markdown_output(pages, output_path, metadata=None):
    """Save markdown output to file"""
    output_path = Path(output_path)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        if metadata and config.SAVE_METADATA:
            f.write(f"# OCR Results\n\n")
            f.write(f"**Generated:** {metadata.get('timestamp', 'N/A')}  \n")
            f.write(f"**Model:** {metadata.get('model', 'N/A')}  \n")
            f.write(f"**Input:** {metadata.get('input_file', 'N/A')}  \n\n")
            f.write(f"---\n\n")
        
        for page in pages:
            f.write(f"## Page {page['page']}\n\n")
            f.write(page['text'])
            f.write("\n\n---\n\n")
    
    return output_path


def create_metadata(input_file, model_name, pages=1):
    """Create metadata dictionary"""
    return {
        'timestamp': datetime.now().isoformat(),
        'model': model_name,
        'input_file': str(input_file),
        'pages': pages,
        'version': config.API_VERSION
    }


def format_time(seconds):
    """Format seconds into human-readable time"""
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = seconds / 60
        return f"{minutes:.1f}m"
    else:
        hours = seconds / 3600
        return f"{hours:.1f}h"


def get_file_size(file_path):
    """Get file size in human-readable format"""
    size = os.path.getsize(file_path)
    
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024.0:
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} TB"


def clean_temp_files(temp_dir=None):
    """Clean up temporary files"""
    temp_dir = temp_dir or config.TEMP_DIR
    
    for file in Path(temp_dir).glob('*'):
        try:
            if file.is_file():
                file.unlink()
        except Exception as e:
            print(f"Warning: Could not delete {file}: {e}")


def batch_files_in_directory(directory, pattern='*'):
    """Get list of supported files in directory"""
    directory = Path(directory)
    files = []
    
    for file in directory.glob(pattern):
        if file.is_file() and is_supported_file(file):
            files.append(file)
    
    return sorted(files)


class ProgressTracker:
    """Simple progress tracker for batch processing"""
    
    def __init__(self, total, description="Processing"):
        self.total = total
        self.current = 0
        self.description = description
        self.start_time = datetime.now()
    
    def update(self, increment=1):
        """Update progress"""
        self.current += increment
        elapsed = (datetime.now() - self.start_time).total_seconds()
        
        if self.current > 0:
            avg_time = elapsed / self.current
            remaining = (self.total - self.current) * avg_time
            print(f"\r{self.description}: {self.current}/{self.total} "
                  f"[{self.current/self.total*100:.1f}%] "
                  f"ETA: {format_time(remaining)}", end='', flush=True)
    
    def finish(self):
        """Finish progress tracking"""
        elapsed = (datetime.now() - self.start_time).total_seconds()
        print(f"\n✅ Completed {self.total} items in {format_time(elapsed)}")