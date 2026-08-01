import os
import fitz  # PyMuPDF
from typing import Dict, Any, Tuple

# Positive keywords required for laptop hardware documentation
LAPTOP_KEYWORDS = {
    "laptop", "notebook", "motherboard", "system board", "battery", "so-dimm",
    "ram", "ssd", "nvme", "heatsink", "fan", "display", "lcd", "edp", "keyboard",
    "touchpad", "dc-in", "power button", "service manual", "maintenance guide",
    "repair manual", "disassembly", "wlan", "wwan", "bios", "uefi", "port"
}

# Negative keywords that immediately reject non-laptop devices
REJECT_KEYWORDS = {
    "apple tv remote", "siri remote", "television", "smart tv", "router",
    "printer", "scanner", "ipod", "apple watch", "galaxy watch", "refrigerator",
    "microwave", "washing machine", "vacuum", "drone", "game console"
}

MANUFACTURER_MAP = {
    "dell": "Dell",
    "lenovo": "Lenovo",
    "thinkpad": "Lenovo",
    "hp": "HP",
    "hewlett-packard": "HP",
    "elitebook": "HP",
    "probook": "HP",
    "apple": "Apple",
    "macbook": "Apple",
    "asus": "ASUS",
    "acer": "Acer",
    "msi": "MSI",
    "framework": "Framework",
    "surface": "Microsoft"
}

def validate_pdf_document(pdf_path: str) -> Tuple[bool, str, Dict[str, Any]]:
    """
    Strict Document Relevance Validator:
    Verifies if a PDF document is a valid, real laptop hardware service/repair manual.
    Rejects generic, unrelated, or non-laptop device documentation.
    """
    if not os.path.exists(pdf_path):
        return False, "File does not exist", {}

    filename = os.path.basename(pdf_path).lower()

    # Check immediate file name reject keywords
    for reject in REJECT_KEYWORDS:
        if reject in filename:
            return False, f"Rejected: Filename contains non-laptop device keyword '{reject}'", {}

    try:
        doc = fitz.open(pdf_path)
    except Exception as e:
        return False, f"Failed to open PDF: {str(e)}", {}

    if len(doc) < 1:
        doc.close()
        return False, "Empty PDF document", {}

    # Inspect text from first 5 pages to determine document type & manufacturer
    sample_text = ""
    for page_num in range(min(5, len(doc))):
        sample_text += " " + doc[page_num].get_text("text").lower()

    doc.close()

    # Check content reject keywords
    for reject in REJECT_KEYWORDS:
        if reject in sample_text:
            return False, f"Rejected: Document content refers to non-laptop device '{reject}'", {}

    # Calculate laptop keyword match density
    keyword_matches = [kw for kw in LAPTOP_KEYWORDS if kw in sample_text or kw in filename]
    
    if len(keyword_matches) < 2:
        return False, f"Rejected: Insufficient laptop hardware context found ({len(keyword_matches)} keywords matched)", {}

    # Identify Manufacturer
    manufacturer = "Generic Laptop"
    for key, mapped_val in MANUFACTURER_MAP.items():
        if key in filename or key in sample_text:
            manufacturer = mapped_val
            break

    # Determine Document Type
    doc_type = "Hardware Manual"
    if "service manual" in filename or "service manual" in sample_text:
        doc_type = "Service Manual"
    elif "repair manual" in filename or "repair manual" in sample_text:
        doc_type = "Repair Manual"
    elif "maintenance" in filename or "maintenance" in sample_text:
        doc_type = "Maintenance Guide"
    elif "troubleshooting" in filename or "troubleshooting" in sample_text:
        doc_type = "Troubleshooting Guide"

    metadata = {
        "is_valid_laptop_doc": True,
        "manufacturer": manufacturer,
        "document_type": doc_type,
        "keyword_matches": keyword_matches,
        "total_pages": len(fitz.open(pdf_path)),
        "confidence": "high" if len(keyword_matches) >= 4 else "medium"
    }

    return True, "Valid Laptop Hardware Document", metadata

if __name__ == "__main__":
    import sys
    test_file = sys.argv[1] if len(sys.argv) > 1 else "pdfs/apple_tv_remote_user_guide.pdf"
    valid, reason, meta = validate_pdf_document(test_file)
    print(f"\n--- VALIDATION RESULT FOR '{test_file}' ---")
    print(f"Valid Laptop Doc: {valid}")
    print(f"Reason: {reason}")
    print(f"Metadata: {meta}")
