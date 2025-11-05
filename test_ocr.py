#!/usr/bin/env python3
"""
Test script for Moondream OCR
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def create_test_image():
    """Create a simple test image with text"""
    # Create image
    img = Image.new('RGB', (800, 400), color='white')
    draw = ImageDraw.Draw(img)
    
    # Add text
    text_lines = [
        "Test Document",
        "",
        "This is a test image for OCR.",
        "It contains multiple lines of text.",
        "",
        "Invoice #12345",
        "Date: 2024-01-15",
        "Total: $99.99",
    ]
    
    y_position = 50
    for line in text_lines:
        draw.text((50, y_position), line, fill='black')
        y_position += 40
    
    # Save
    test_path = Path('input/test_image.jpg')
    test_path.parent.mkdir(exist_ok=True)
    img.save(test_path)
    
    print(f"✅ Created test image: {test_path}")
    return test_path


def test_core():
    """Test the core OCR engine"""
    print("\n" + "="*60)
    print("Testing Core OCR Engine")
    print("="*60)
    
    try:
        from ocr_core import MoondreamOCR
        
        # Create OCR engine
        ocr = MoondreamOCR()
        
        # Create test image
        test_image = create_test_image()
        
        # Test extraction
        print("\n📝 Extracting text from test image...")
        result = ocr.extract_from_image(test_image)
        
        print("\n" + "="*60)
        print("Extracted Text:")
        print("="*60)
        print(result['text'])
        print("\n" + "="*60)
        print(f"Processing Time: {result['processing_time']:.2f}s")
        print(f"Success: {result['success']}")
        print("="*60)
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_cli():
    """Test the CLI"""
    print("\n" + "="*60)
    print("Testing CLI")
    print("="*60)
    
    try:
        import subprocess
        
        # Create test image
        test_image = create_test_image()
        
        # Run CLI
        cmd = [sys.executable, 'ocr_cli.py', str(test_image), '--quiet']
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            print("✅ CLI test passed")
            return True
        else:
            print(f"❌ CLI test failed: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_utils():
    """Test utility functions"""
    print("\n" + "="*60)
    print("Testing Utilities")
    print("="*60)
    
    try:
        import utils
        
        # Test file detection
        print("✅ is_supported_file('test.pdf'):", utils.is_supported_file('test.pdf'))
        print("✅ is_supported_file('test.jpg'):", utils.is_supported_file('test.jpg'))
        print("✅ is_supported_file('test.txt'):", utils.is_supported_file('test.txt'))
        
        # Test path generation
        output_path = utils.get_output_path('input/test.pdf', 'txt')
        print(f"✅ Output path: {output_path}")
        
        # Test metadata
        metadata = utils.create_metadata('test.pdf', 'model-name')
        print(f"✅ Metadata created: {metadata.keys()}")
        
        print("✅ All utility tests passed")
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_all():
    """Run all tests"""
    print("\n" + "="*60)
    print("🧪 Moondream OCR Test Suite")
    print("="*60)
    
    tests = [
        ("Utils", test_utils),
        ("Core OCR", test_core),
        ("CLI", test_cli),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            success = test_func()
            results.append((name, success))
        except Exception as e:
            print(f"❌ {name} test crashed: {e}")
            results.append((name, False))
    
    # Summary
    print("\n" + "="*60)
    print("Test Summary")
    print("="*60)
    
    for name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {name}")
    
    passed = sum(1 for _, s in results if s)
    total = len(results)
    
    print("\n" + "="*60)
    print(f"Results: {passed}/{total} tests passed")
    print("="*60)
    
    return passed == total


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Test Moondream OCR')
    parser.add_argument('--test', choices=['all', 'utils', 'core', 'cli'], default='all')
    
    args = parser.parse_args()
    
    if args.test == 'all':
        success = test_all()
    elif args.test == 'utils':
        success = test_utils()
    elif args.test == 'core':
        success = test_core()
    elif args.test == 'cli':
        success = test_cli()
    
    sys.exit(0 if success else 1)