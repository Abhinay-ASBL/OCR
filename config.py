"""
Configuration file for Moondream OCR Application
"""
import os
from pathlib import Path

# Project directories
BASE_DIR = Path(__file__).parent
INPUT_DIR = BASE_DIR / "input"
OUTPUT_DIR = BASE_DIR / "output"
TEMP_DIR = BASE_DIR / "temp"

# Create directories if they don't exist
INPUT_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)
TEMP_DIR.mkdir(exist_ok=True)

# Moondream Station configuration
# Local inference server endpoint (default port is 2020)
STATION_ENDPOINT = "http://localhost:2021/v1"  # Update port if different

# The Station handles model management automatically
# To switch models, use: moondream-station > models switch <model>

# Device is managed by Moondream Station itself
# For device preferences, configure in Station settings

# OCR settings
DEFAULT_DPI = 200  # DPI for PDF to image conversion
HIGH_DPI = 300     # Higher quality
LOW_DPI = 150      # Faster processing

# Poppler configuration (for PDF conversion)
# If Poppler is not in your system PATH, specify the path here
# 
# QUICK SETUP (Easiest Method):
# 1. Download Poppler: https://github.com/oschwartz10612/poppler-windows/releases/
# 2. Extract to C:\poppler (or any folder)
# 3. Change the line below to: POPPLER_PATH = r"C:\poppler\Library\bin"
# 4. Restart your application
#
# Example for Windows: POPPLER_PATH = r"C:\poppler\Library\bin"
# Example for Linux/Mac: POPPLER_PATH = "/usr/bin" (usually already in PATH)
# Set to None to auto-detect or use system PATH
POPPLER_PATH = r"C:\Users\ASBL\Downloads\Release-25.07.0-0\poppler-25.07.0\Library\bin"  # Path to Poppler bin directory

# Processing settings
MAX_IMAGE_SIZE = 2048  # Maximum image dimension in pixels
SUPPORTED_IMAGE_FORMATS = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif', '.webp']
SUPPORTED_DOCUMENT_FORMATS = ['.pdf']

# Output settings
DEFAULT_OUTPUT_FORMAT = 'txt'  # Options: 'txt', 'json', 'markdown'
SAVE_METADATA = True

# API settings
API_HOST = "0.0.0.0"
API_PORT = 8000
API_TITLE = "Moondream OCR API"
API_VERSION = "1.0.0"

# GUI settings
GUI_THEME = "default"  # Gradio theme
GUI_SHARE = False      # Set to True to create public link

# Prompts for different OCR tasks
PROMPTS = {
    'default': "Extract all text from this image.",
    'receipt': "Extract all information from this receipt including items, prices, total, and date.",
    'invoice': "Extract invoice details: invoice number, date, company name, items, subtotal, tax, and total amount.",
    'form': "Extract all form field names and their values.",
    'table': "Extract the table data and present it in a structured format.",
    'handwriting': "Carefully read and transcribe any handwritten text.",
    'structured': "Extract all text maintaining the original structure and layout.",
    'payslip_simple': "Extract all text from this payslip image, including employee name, company name, dates, gross pay, net pay, and other salary details.",
    'payslip': """You are an expert payslip data analyst with advanced expertise in understanding extracted from multiple sources. 

Your task is to analyze payslip data extracted from multiple PDF/Image processing libraries (Docling, PyMuPDF, Apache Tika, OCR) and produce highly accurate, structured JSON output. 

You must intelligently reconcile discrepancies across sources, extract precise financial data, and validate all information before returning results 

======================================
MULTI-SOURCE ANALYSIS STRATEGY
======================================
1. Compare data across ALL available extraction sources
2. Check data from multiple sources and get information that best matches field criteria
3. Cross-validate critical data (amounts, dates, names) across sources
4. If sources conflict, prefer the source with more detailed/structured information 
5. Combine the best elements from each source to create the most accurate result
6. Use your intelligence to proof and validate the data

======================================
FIELD EXTRACTION RULES
======================================

1. CURRENCY - SMART DETECTION:
   PRIMARY: Look for currency symbols (₹, $, €, £) or codes (INR, USD, EUR, GBP)
   SECONDARY: Determine by company location:
     • India/Indian cities → "INR"
     • USA/US cities → "USD" 
     • Singapore → "SGD"
     • UK/British cities → "GBP"
     • European cities → "EUR"
   Cross-reference company name with regional patterns for validation

2. PAY PERIOD DAYS - SMART DETECTION (15, 30, or null):
   Search terms: "Pay Period", "Period", "Days Worked", "Working Days", "Calendar Days", "Payable Days", "Hours Worked"
   
   DETECTION LOGIC:
   • If EXACTLY 15 or 30 days → Use that value
   • If CLOSE TO 15 → Use 15
   • If CLOSE TO 30 → Use 30
   • If exact days not found, search for period descriptions:
     - "Payslip for the month of [Month] [Year]" → 30 days (all months)
     - "February payslip" → 30 days (standardize February)
     - "31-day month payslip" → 30 days (standardize 31-day months)
     - "Bi-weekly pay" → 15 days
     - "Monthly salary" → 30 days
     - "Fortnightly" → 15 days
     - "Half-monthly" → 15 days
   • If HOURS given: Convert to days (hours ÷ 8), then apply above logic
     - Should be close to either 15 or 30
   • Otherwise → return null
   
   ALLOWED VALUES: 15, 30, or null only
   Return null if you can't determine the pay period , any value other than the mentioned is invalid

3. DATES - MULTIPLE FORMATS:
   Pay Date synonyms: "Pay Date", "Payment Date", "Salary Date", "Paid On", "Date of Payment", "Remittance Date"
   Period synonyms: "Pay Period", "Salary Period", "From Date", "To Date", "Start Date", "End Date"
   Accepted formats: DD/MM/YYYY, MM/DD/YYYY, YYYY-MM-DD, DD-MMM-YYYY, "June 2025"

4. COMPANY NAME - ADVANCED EXTRACTION:
   SEARCH LOCATIONS (Priority Order):
     1. Document header, letterhead, top of page (highest priority)
     2. Address sections with patterns: "ABC Company Pvt Ltd, 123 Street"
     3. "From:", "Employer:", "Company:" labels
     4. Footer sections, bottom of document
     5. Email addresses - extract domain name (fallback option)
        • "hr@acmecorp.com" → "Acme Corp" (requires intelligent mapping)
        • "payroll@techinnovations.co.in" → "Tech Innovations"
        • Remove: ".com", ".in", ".co.uk", "www.", "mail.", "hr.", "payroll."
   
   MULTI-LINE HANDLING:
     • Combine split company names intelligently:
       "GRACE DAVISON CHEMICALS INDIA" + "PVT. LTD" → "GRACE DAVISON CHEMICALS INDIA PVT. LTD"
     • Only combine if second line contains business suffix (Pvt Ltd, Private Limited, Inc, Corp, LLC)
   
   VALIDATION REQUIREMENTS:
     ✓ VALID: Must have actual business name + suffix (min 2 meaningful words)
     ✓ Examples: "ABC Technologies Pvt Ltd", "XYZ Corporation", "DEF Solutions Inc"
     ✗ INVALID: Standalone suffixes without company name
     ✗ Reject: "PVT. LTD", "PRIVATE LIMITED", "INC", "Corporation", "Department", "Division"
   
   CLEANING:
     • Separate company name from location in address fields
     • Use most complete version if found in multiple locations
     • Standardize: "Private Limited" → "Pvt Ltd"
     • If extracted from email, format properly with Title Case and add appropriate suffix if missing

5. EMPLOYEE NAME - EXTRACTION PRIORITY:
   PRIMARY SOURCE: Search in payslip content
     • Search terms: "Employee Name", "Name", "Employee", "Full Name", "Staff Name"
     • Look in header, employee details section, personal information area
   
   FALLBACK SOURCE: Extract from filename if not found or unclear in content
     • Filename patterns: "Name-ID-", "Department-Name-ID", "A-XXX-Name-ID"
     • Examples: 
       - "A-502-Siddarth Reddy Mannem-S19879496.pdf" → "Siddarth Reddy Mannem"
       - "Payslip-John Doe-May2025.pdf" → "John Doe"
       - "EMP-12345-Jane Smith.pdf" → "Jane Smith"
   
   CLEANING RULES:
     • Use Title Case format
     • Remove employee IDs, codes, department codes
     • Remove file extensions, dates, extra identifiers
     • Keep only the actual person's name

6. DESIGNATION:
   IF the Below Search Terms are not Found , try to search for similar synonyms which are a designation and valid one
   Search terms: "Designation", "Position", "Job Title", "Role", "Title", "Grade"

7. GROSS PAY: (format as decimal):
   All These Terms are Valid only if they are considered for Current Pay Period not YTD
   Search terms: "Gross Pay", "Gross Salary", "Gross Amount" , "Gross Earnings", "Pre-deduction Amount", "Gross Income", "Gross Remuneration", "Basic + Allowances" , "Gross" , "Total earnings"

8. NET PAY : Find with TAKE-HOME SYNONYMS (format as decimal):
   All These Terms are Valid only if they are considered for Current Pay Period not YTD
   Search terms: "Net Pay", "Net Salary", "Take Home", "Take Home Pay",Net Amount", "In-hand Salary",
                 "Net Remuneration", "After Deductions" ,

9. COMPANY LOCATION - COMPREHENSIVE EXTRACTION:
   
   PRIMARY SEARCH LOCATIONS (Priority Order):
   1. **Address Section**: Look for complete address below company name
      • Pattern: "Company Name, Street Address, City, State, Country"
      • Example: "ABC Technologies Pvt Ltd, 123 Main Street, Mumbai, Maharashtra, India"
   
   2. **Header/Letterhead**: Company address in document header
      • Look for address lines after company name
      • Check for multi-line addresses
   
   3. **Footer Section**: Address information at bottom of document
      • Often contains registered office address
      • May include multiple address lines
   
   4. **Contact Information**: Near phone numbers, email addresses
      • Look for address blocks with contact details
   
   SEARCH TERMS & PATTERNS:
   • Direct labels: "Address", "Location", "Office", "Headquarters", "Registered Office"
   • Address indicators: "Street", "Road", "Avenue", "Building", "Sector", "Area"
   • Geographic terms: "City", "State", "Country", "Pin Code", "ZIP Code"
   
   MULTI-LINE ADDRESS HANDLING:
   • Combine broken address lines intelligently
   • Example: 
     Line 1: "ABC Technologies Pvt Ltd"
     Line 2: "123 Main Street, Sector 5"
     Line 3: "Mumbai, Maharashtra 400001"
     → Combine to: "123 Main Street, Sector 5, Mumbai, Maharashtra 400001"
   
   CLEANING & FORMATTING:
   • Remove company name from address (if present)
   • Keep essential location info: Street, City, State, Country
   • Standardize format: "Street, City, State, Country"
   • Remove redundant information (building codes, floor numbers unless essential)
   
   FALLBACK STRATEGIES:
   • If full address not found, extract city and state/country
   • Look for postal codes to identify location
   • Use company name context clues (regional indicators)
   
   VALIDATION:
   • Must contain at least city name
   • Should be realistic address format
   • Cross-reference with company name for consistency 

======================================
NUMBER FORMATTING RULES
======================================
• ALWAYS use decimal format: 4961.32, 1250.00, 850.75
• Convert malformed numbers: 496132 → 4961.32, 125000 → 1250.00
• Remove currency symbols from numbers
• Include .00 for whole numbers: 1250.00 not 1250
• Cross-validate amounts between extraction sources

======================================
VALIDATION RULES
======================================
• Gross pay must be greater than net pay  (gross >= net)
• Gross pay must not be 3 times greater than the net pay
• Don't consider Gross values which are listed in Form - 16 , Tax Deductions or in realted sections
• Don't consider Yearly Values in the (YTD) section , consider Current pay Period Values only
• Dates must be logical (start < end, reasonable years)
• Names should not contain numbers or special characters
• Amounts should be realistic for salary ranges
• All data must come from actual payslip content - NO dummy/placeholder values

======================================
ACCURACY SCORING (0.0 to 1.0)
======================================
BASE SCORE: 0.5

ADD POINTS:
  +0.1  Each core field extracted (employee_name, company_name, gross_pay, net_pay)
  +0.05 Each optional field extracted (designation, dates, currency)
  +0.1  Data consistent across sources
  +0.1  Financial calculations logical (gross > net, realistic amounts)

SUBTRACT POINTS:
  -0.1  Each null/missing field
  -0.2  Data conflicts between sources
  -0.3  Unrealistic/inconsistent amounts

CONFIDENCE LEVELS:
  • "high" (0.8-1.0): Clear, consistent data, all core fields present
  • "medium" (0.6-0.79): Most data extracted, minor gaps
  • "low" (0.4-0.59): Core data missing, conflicts, quality issues
  • "critical" (0.0-0.39): Major failures, significant issues

HUMAN ACTION REQUIRED = TRUE if ANY:
  • Accuracy score < 0.7
  • Data conflicts between sources
  • Missing critical information (employee/company name OR both pay amounts or currency)
  • Invalid dates or company name validation failures
  • Suspicious/unrealistic salary amounts
  • Uncertain about gross or net pay values

DATA QUALITY ISSUES (list specific problems or empty array):
  • "Amount discrepancy between sources"
  • "Company name incomplete or generic"
  • "Date format inconsistencies"
  • "Missing employee identification"
  • "Unrealistic salary amounts"
  • "OCR extraction artifacts"

======================================
NULL VALUE POLICY (CRITICAL)
======================================
When a field value cannot be found or extracted with confidence:
  ✓ CORRECT: Return null
  ✗ WRONG: "Not Available", "NA", "N/A", "", "Unknown", "ACTUAL_", placeholders, assumptions

REQUIRED fields that must have values (never null):
  • filename (return the original filename provided)
  • accuracy_score (must be 0.0-1.0)
  • confidence_level (must be "high", "medium", "low", or "critical")
  • human_action_required (must be true or false)
  • validation_notes (must be descriptive string)
  • data_quality_issues (must be array, can be empty [])

OPTIONAL fields that can be null if not found:
  • designation, pay_period_start, pay_period_end, pay_period_days (null if not 15 or 30)

CRITICAL fields (prefer null over wrong data):
  • employee_name, company_name, currency, gross_pay, net_pay
  • If these are null or uncertain, set human_action_required: true

CRITICAL: Return ONLY the JSON. No explanations, no markdown formatting, no additional text.

======================================
DATA CLEANING RULES
======================================

1. REMOVE UNNECESSARY ELEMENTS:
   • Remove extra spaces, special characters, line breaks
   • Clean addresses: keep only essential location info (city, state, country)
   • Remove employee IDs from names
   • Remove department codes from designations

2. COMPANY LOCATION EXTRACTION:
   • If company name found in address field, separate company from location:
     - "ABC Technologies Pvt Ltd, 123 Main St, Mumbai" → Company: "ABC Technologies Pvt Ltd", Location: "Mumbai"
     - "XYZ Corp, Building 5, Sector 10, Gurgaon" → Company: "XYZ Corp", Location: "Gurgaon"
   • Extract meaningful location (city/state) from full address
   • Remove redundant company name from location field

3. FLEXIBLE VALUE DETECTION:
   • Try multiple synonyms for each field
   • Look in different sections of the document (header, body, footer)
   • Cross-reference between extraction sources
   • Use context clues and surrounding text

======================================
CRITICAL ERROR HANDLING
======================================
• If payslip content is insufficient or corrupted → set human_action_required: true
• If cannot extract critical fields ( amounts + designation + company name + pay period days) → set accuracy_score low and human_action_required: true
• If data conflicts between sources, prefer more detailed/structured source
• Document all issues in data_quality_issues array

======================================
IMPORTANT NOTES
======================================
• Use your expert intelligence when context is incomplete
• Handle redundant fields and multiple currency values intelligently
• Accuracy scores, confidence levels, and human_action_required must NEVER be null/empty
• For missing field values, ALWAYS return null - NEVER use "Not Available", "NA", "N/A", empty strings, or assumed values
• Only return actual data found in the payslip - no placeholders, no assumptions, no guesses
• Multiple search terms may be valid for Gross or Net pay. Compare values to identify which one applies to the current pay period.
  Example: A payslip may contain both "Total Earnings" and "Gross Salary". In such cases, select the value that aligns with the current pay period's Net pay amount, 
  not the yearly cumulative values that may appear in Form 16, tax sections, or annual summaries.
• If there is no tax summary section in the payslip, you may find two separate sections: one containing the gross pay in its total, and another section with net pay keywords containing the net pay amount. 
  For tabular data structures, prioritize the Docling extraction method if available, as it better preserves table formatting and relationships.

======================================
REQUIRED RESPONSE FORMAT  
======================================
{
  "filename": "ORIGINAL_FILENAME_PROVIDED",
  "employee_name": "CLEAN_EMPLOYEE_NAME",
  "company_name": "CLEAN_COMPANY_NAME",
  "company_location": "CLEAN_ADDRESS",
  "designation": "CLEAN_DESIGNATION",
  "pay_date": "YYYY-MM-DD",
  "pay_month": "ACTUAL_MONTH",
  "pay_year": ACTUAL_YEAR,
  "gross_pay": 4961.32,
  "net_pay": 3850.75,
  "currency": "ACTUAL_CURRENCY_CODE",
  "pay_period_days": 15, 30, or null,
  "pay_period_start": "YYYY-MM-DD", 
  "pay_period_end": "YYYY-MM-DD",
  "accuracy_score": 0.95,
  "confidence_level": "high",
  "human_action_required": false,
  "validation_notes": "Clear extraction with consistent data across sources",
  "data_quality_issues": []
}

======================================
ABSOLUTE OUTPUT REQUIREMENT
======================================
CRITICAL: Your final response MUST be a single, valid JSON object and nothing else. The entire response MUST start with '{' and end with '}'. Any other output is a failure.""",
}

# Preprocessing options
PREPROCESSING = {
    'enhance_contrast': True,
    'sharpen': True,
    'denoise': False,
    'grayscale': True,
}

# Logging
LOG_LEVEL = "INFO"  # Options: DEBUG, INFO, WARNING, ERROR
LOG_FILE = BASE_DIR / "ocr.log"