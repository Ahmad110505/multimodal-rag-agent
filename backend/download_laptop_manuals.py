import os
import sys
import requests

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

try:
    from backend.app.validate_document import validate_pdf_document
except ImportError:
    from app.validate_document import validate_pdf_document

DOCS_DIR = os.path.join(BASE_DIR, "documents")
PDFS_DIR = os.path.join(BASE_DIR, "pdfs")
os.makedirs(DOCS_DIR, exist_ok=True)
os.makedirs(PDFS_DIR, exist_ok=True)

# Verified Working Laptop Hardware Service Manual URLs from Dell & Official Vendors
LAPTOP_MANUAL_URLS = {
    "dell_latitude_7490_service_manual.pdf": {
        "url": "https://dl.dell.com/topicset/latitude-14-7490-laptop_service-manual_en-us.pdf",
        "manufacturer": "Dell",
        "family": "Latitude",
        "model": "Latitude 7490"
    },
    "dell_inspiron_15_3552_service_manual.pdf": {
        "url": "https://dl.dell.com/manuals/all-products/esuprt_laptop/esuprt_inspiron_laptop/inspiron-15-3552-laptop_service%20manual_en-us.pdf",
        "manufacturer": "Dell",
        "family": "Inspiron",
        "model": "Inspiron 15 3552"
    },
    "dell_latitude_e6410_service_manual.pdf": {
        "url": "https://dl.dell.com/manuals/all-products/esuprt_laptop/esuprt_latitude_laptop/latitude-e6410_service%20manual_en-us.pdf",
        "manufacturer": "Dell",
        "family": "Latitude",
        "model": "Latitude E6410"
    }
}

def purge_unrelated_documents():
    """Purges any non-laptop PDFs or leftover test files."""
    print("[PURGE] Scanning for non-laptop documents to remove...")
    dirs_to_check = [PDFS_DIR, DOCS_DIR, os.path.join(BASE_DIR, "backend", "docs_library")]
    purged_count = 0

    for d in dirs_to_check:
        if os.path.exists(d):
            for root, _, files in os.walk(d):
                for file in files:
                    if file.endswith(".pdf"):
                        full_path = os.path.join(root, file)
                        is_valid, reason, _ = validate_pdf_document(full_path)
                        if not is_valid:
                            print(f"[PURGED] Removing non-laptop document: {file} ({reason})")
                            try:
                                os.remove(full_path)
                                purged_count += 1
                            except Exception as e:
                                print(f"[WARNING] Failed to remove {full_path}: {e}")

    print(f"[PURGE COMPLETE] Removed {purged_count} non-laptop documents.")

def download_verified_laptop_manuals():
    purge_unrelated_documents()
    print("\n==========================================================")
    print("[DOWNLOAD] Fetching Official Real Laptop Hardware Service Manuals...")
    print("==========================================================")

    downloaded = []

    for filename, info in LAPTOP_MANUAL_URLS.items():
        mfg_dir = os.path.join(DOCS_DIR, info["manufacturer"].lower(), info["family"].lower())
        os.makedirs(mfg_dir, exist_ok=True)

        target_pdf_path = os.path.join(mfg_dir, filename)
        pdf_copy_path = os.path.join(PDFS_DIR, filename)

        if os.path.exists(target_pdf_path) and os.path.getsize(target_pdf_path) > 50000:
            size_mb = round(os.path.getsize(target_pdf_path) / 1024 / 1024, 2)
            print(f"[EXISTS] {filename} ({size_mb} MB) -> {info['manufacturer']} {info['model']}")
            downloaded.append(target_pdf_path)
            continue

        print(f"[DOWNLOADING] {info['manufacturer']} {info['model']} Manual from {info['url']}...")
        try:
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
            response = requests.get(info["url"], headers=headers, timeout=120, stream=True)

            if response.status_code == 200:
                with open(target_pdf_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)

                # Validate downloaded document
                is_valid, reason, meta = validate_pdf_document(target_pdf_path)
                if is_valid:
                    size_mb = round(os.path.getsize(target_pdf_path) / 1024 / 1024, 2)
                    print(f"[VERIFIED & SAVED] {filename} ({size_mb} MB) - {meta['total_pages']} Pages!")
                    
                    with open(target_pdf_path, "rb") as sf, open(pdf_copy_path, "wb") as df:
                        df.write(sf.read())
                        
                    downloaded.append(target_pdf_path)
                else:
                    print(f"[REJECTED] Downloaded file failed validation: {reason}")
                    os.remove(target_pdf_path)
            else:
                print(f"[WARNING] HTTP {response.status_code} when downloading {filename}")
        except Exception as e:
            print(f"[ERROR] Downloading {filename} failed: {e}")

    return downloaded

if __name__ == "__main__":
    download_verified_laptop_manuals()
