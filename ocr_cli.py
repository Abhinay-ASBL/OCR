#!/usr/bin/env python3
"""
Command-Line Interface for Moondream OCR
"""
import argparse
import sys
from pathlib import Path
import config
import utils
from ocr_core import MoondreamOCR


def main():
    """Main CLI function"""
    parser = argparse.ArgumentParser(
        description='Moondream 0.5B OCR - Extract text from PDFs and images',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process a single PDF
  python ocr_cli.py document.pdf
  
  # Process an image with custom output
  python ocr_cli.py receipt.jpg -o receipt_text.txt
  
  # Process with high DPI and markdown output
  python ocr_cli.py document.pdf --dpi 300 --format markdown
  
  # Process specific document type
  python ocr_cli.py invoice.pdf --type invoice
  
  # Batch process all PDFs in a folder
  python ocr_cli.py ./documents/*.pdf
  
  # Process folder
  python ocr_cli.py ./documents/ --batch
        """
    )
    
    # Required arguments
    parser.add_argument(
        'input',
        nargs='+',
        help='Input file(s) or directory to process'
    )
    
    # Output options
    parser.add_argument(
        '-o', '--output',
        help='Output file path (auto-generated if not specified)'
    )
    
    parser.add_argument(
        '--format',
        choices=['txt', 'json', 'markdown'],
        default=config.DEFAULT_OUTPUT_FORMAT,
        help=f'Output format (default: {config.DEFAULT_OUTPUT_FORMAT})'
    )
    
    # Processing options
    parser.add_argument(
        '--dpi',
        type=int,
        default=config.DEFAULT_DPI,
        help=f'DPI for PDF conversion (default: {config.DEFAULT_DPI})'
    )
    
    parser.add_argument(
        '--type',
        choices=list(config.PROMPTS.keys()),
        default='default',
        help='Document type for specialized OCR'
    )
    
    parser.add_argument(
        '--no-preprocess',
        action='store_true',
        help='Disable image preprocessing'
    )
    
    # Batch processing
    parser.add_argument(
        '--batch',
        action='store_true',
        help='Process all supported files in directory'
    )
    
    # Device selection
    parser.add_argument(
        '--device',
        choices=['cpu', 'cuda'],
        default=config.DEVICE,
        help=f'Device to use (default: {config.DEVICE})'
    )
    
    # Quiet mode
    parser.add_argument(
        '--quiet',
        action='store_true',
        help='Suppress progress messages'
    )
    
    args = parser.parse_args()
    
    # Redirect output if quiet mode
    if args.quiet:
        import os
        sys.stdout = open(os.devnull, 'w')
    
    try:
        # Initialize OCR engine
        print("🚀 Initializing Moondream OCR...")
        ocr = MoondreamOCR(device=args.device)
        
        # Get list of files to process
        files = []
        for input_path in args.input:
            path = Path(input_path)
            
            if path.is_file():
                if utils.is_supported_file(path):
                    files.append(path)
                else:
                    print(f"⚠️  Skipping unsupported file: {path}")
            
            elif path.is_dir():
                if args.batch:
                    dir_files = utils.batch_files_in_directory(path)
                    files.extend(dir_files)
                    print(f"📁 Found {len(dir_files)} files in {path}")
                else:
                    print(f"⚠️  {path} is a directory. Use --batch to process all files.")
            
            else:
                print(f"❌ Not found: {path}")
        
        if not files:
            print("❌ No files to process!")
            sys.exit(1)
        
        print(f"\n📋 Processing {len(files)} file(s)...\n")
        
        # Get prompt for document type
        prompt = config.PROMPTS[args.type]
        
        # Process files
        if len(files) == 1:
            # Single file processing
            file = files[0]
            results = ocr.process_file(
                file,
                prompt=prompt,
                dpi=args.dpi,
                preprocess=not args.no_preprocess
            )
            
            # Save results
            output_path = args.output or utils.get_output_path(file, args.format)
            ocr.save_results(results, output_path, args.format)
            
            print(f"\n✅ Successfully processed: {file.name}")
            print(f"💾 Output saved to: {output_path}")
        
        else:
            # Batch processing
            for file in files:
                print(f"\n{'='*60}")
                print(f"Processing: {file.name}")
                print(f"{'='*60}")
                
                try:
                    results = ocr.process_file(
                        file,
                        prompt=prompt,
                        dpi=args.dpi,
                        preprocess=not args.no_preprocess
                    )
                    
                    # Save results with auto-generated name
                    output_path = utils.get_output_path(file, args.format)
                    ocr.save_results(results, output_path, args.format)
                    
                    print(f"✅ Success: {output_path}")
                
                except Exception as e:
                    print(f"❌ Error processing {file.name}: {e}")
            
            print(f"\n{'='*60}")
            print(f"✅ Batch processing complete!")
            print(f"📁 Results saved to: {config.OUTPUT_DIR}")
    
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        sys.exit(1)
    
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)
    
    finally:
        # Clean up temp files
        utils.clean_temp_files()


if __name__ == '__main__':
    main()