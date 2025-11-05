#!/usr/bin/env python3
"""
Gradio GUI for Moondream OCR
"""
import gradio as gr
from pathlib import Path
import config
import utils
from ocr_core import MoondreamOCR


# Initialize OCR engine globally
print("🚀 Starting Moondream OCR GUI...")
ocr = MoondreamOCR()


def process_file_gui(file, document_type, dpi, output_format, preprocess):
    """
    Process file uploaded through GUI
    
    Args:
        file: Uploaded file object
        document_type: Type of document
        dpi: DPI for PDF conversion
        output_format: Output format
        preprocess: Whether to preprocess
    
    Returns:
        Tuple of (extracted_text, output_file_path, status_message)
    """
    if file is None:
        return "❌ No file uploaded", None, "Please upload a file"
    
    try:
        # Get file path
        input_path = Path(file.name)
        
        # Check if supported
        if not utils.is_supported_file(input_path):
            return (
                f"❌ Unsupported file format: {input_path.suffix}",
                None,
                "Please upload a PDF or image file"
            )
        
        # Get prompt
        prompt = config.PROMPTS[document_type]
        
        # Process file
        results = ocr.process_file(
            input_path,
            prompt=prompt,
            dpi=int(dpi),
            preprocess=preprocess
        )
        
        # Extract text
        if isinstance(results, list):
            text = '\n\n'.join([
                f"{'='*50}\nPage {r['page']}\n{'='*50}\n{r['text']}"
                for r in results
            ])
        else:
            text = results['text']
        
        # Save to file
        output_path = utils.get_output_path(input_path, output_format)
        ocr.save_results(results, output_path, output_format)
        
        # Status message
        num_pages = len(results) if isinstance(results, list) else 1
        total_time = sum(r['processing_time'] for r in results) if isinstance(results, list) else results['processing_time']
        
        status = f"""✅ **Processing Complete!**
        
- **File:** {input_path.name}
- **Pages:** {num_pages}
- **Processing Time:** {total_time:.2f}s
- **Output:** {output_path.name}
- **Format:** {output_format}
        """
        
        return text, str(output_path), status
    
    except Exception as e:
        error_msg = f"❌ Error: {str(e)}"
        return error_msg, None, error_msg


def create_gui():
    """Create Gradio interface"""
    
    with gr.Blocks(
        title="Moondream OCR",
        theme=gr.themes.Soft()
    ) as demo:
        
        gr.Markdown("""
        # 🌙 Moondream OCR with Station
        
        Extract text from PDFs and images using AI. Fast, accurate, and runs entirely on your computer!
        
        **Powered by:** Moondream Station (local inference engine)
        **Supported formats:** PDF, JPG, PNG, TIFF, BMP, WebP
        """)
        
        with gr.Row():
            with gr.Column(scale=1):
                # Input section
                gr.Markdown("## 📤 Upload File")
                
                file_input = gr.File(
                    label="Select PDF or Image",
                    file_types=['.pdf', '.jpg', '.jpeg', '.png', '.tiff', '.tif', '.bmp', '.webp']
                )
                
                document_type = gr.Dropdown(
                    choices=list(config.PROMPTS.keys()),
                    value='default',
                    label="Document Type",
                    info="Select the type of document for optimized OCR"
                )
                
                with gr.Accordion("⚙️ Advanced Settings", open=False):
                    dpi = gr.Slider(
                        minimum=100,
                        maximum=400,
                        value=config.DEFAULT_DPI,
                        step=50,
                        label="PDF Resolution (DPI)",
                        info="Higher = better quality but slower"
                    )
                    
                    output_format = gr.Radio(
                        choices=['txt', 'json', 'markdown'],
                        value='txt',
                        label="Output Format"
                    )
                    
                    preprocess = gr.Checkbox(
                        value=True,
                        label="Enhance Image Quality",
                        info="Apply preprocessing for better OCR"
                    )
                
                process_btn = gr.Button(
                    "🚀 Extract Text",
                    variant="primary",
                    size="lg"
                )
            
            with gr.Column(scale=2):
                # Output section
                gr.Markdown("## 📄 Extracted Text")
                
                status_output = gr.Markdown()
                
                text_output = gr.Textbox(
                    label="Extracted Text",
                    lines=20,
                    max_lines=30,
                    show_copy_button=True
                )
                
                file_output = gr.File(
                    label="Download Results"
                )
        
        # Examples
        gr.Markdown("## 📚 Examples")
        gr.Markdown("""
        **Tips for best results:**
        - Use high-quality scans (200+ DPI for PDFs)
        - Ensure good lighting for photos
        - Keep text horizontal and clear
        - For tables, use 'table' document type
        - For invoices/receipts, use the corresponding type
        """)
        
        # Connect the button
        process_btn.click(
            fn=process_file_gui,
            inputs=[file_input, document_type, dpi, output_format, preprocess],
            outputs=[text_output, file_output, status_output]
        )
        
        # Footer
        gr.Markdown(f"""
        ---
        **Engine:** Moondream Station | **Endpoint:** {config.STATION_ENDPOINT} | **Version:** 1.0.0
        
        💡 This runs entirely on your computer - no data is sent to the cloud!
        """)
    
    return demo


def launch_gui(share=False, server_name="127.0.0.1", server_port=7860):
    """Launch the Gradio interface"""
    demo = create_gui()
    
    print("\n" + "="*60)
    print("🌙 Moondream OCR GUI is ready!")
    print("="*60)
    
    demo.launch(
        share=share,
        server_name=server_name,
        server_port=server_port,
        show_error=True
    )


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Launch Moondream OCR GUI')
    parser.add_argument('--share', action='store_true', help='Create public link')
    parser.add_argument('--port', type=int, default=7860, help='Port number')
    parser.add_argument('--host', default='127.0.0.1', help='Host address')
    
    args = parser.parse_args()
    
    launch_gui(
        share=args.share,
        server_name=args.host,
        server_port=args.port
    )