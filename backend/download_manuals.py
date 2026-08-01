import os
import requests

DOCS_DIR = "backend/docs_library"
PDFS_DIR = "pdfs"
os.makedirs(DOCS_DIR, exist_ok=True)
os.makedirs(PDFS_DIR, exist_ok=True)

# List of official technician PDF service manuals from major hardware vendors
MANUAL_URLS = {
    "apple_tv_remote_user_guide.pdf": "https://cdsassets.apple.com/live/6GJYWVAV/user/apple-tv-remote.pdf",
    "dell_latitude_7490_service_manual.pdf": "https://dl.dell.com/topicset/latitude-14-7490-laptop_service-manual_en-us.pdf",
}

def download_manuals():
    print("==========================================================")
    print("[DOWNLOADING] Official Hardware Technician PDF Manuals...")
    print("==========================================================")

    for filename, url in MANUAL_URLS.items():
        filepath = os.path.join(PDFS_DIR, filename)
        if os.path.exists(filepath) and os.path.getsize(filepath) > 10000:
            size_mb = round(os.path.getsize(filepath) / 1024 / 1024, 2)
            print(f"[EXISTS] {filename} ({size_mb} MB)")
            continue

        print(f"[DOWNLOADING] {filename} from {url}...")
        try:
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
            response = requests.get(url, headers=headers, timeout=90, stream=True)
            if response.status_code == 200:
                with open(filepath, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                size_mb = round(os.path.getsize(filepath) / 1024 / 1024, 2)
                print(f"[SUCCESS] Successfully downloaded {filename} ({size_mb} MB)!")
            else:
                print(f"[WARNING] Failed to download {filename} (HTTP {response.status_code})")
        except Exception as e:
            print(f"[ERROR] Error downloading {filename}: {e}")

if __name__ == "__main__":
    download_manuals()
