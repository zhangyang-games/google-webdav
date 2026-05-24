from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import shutil, os, xml.etree.ElementTree as ET
from urllib.request import urlopen, Request
from urllib.parse import quote
import base64, json

app = FastAPI()

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# WebDAV config
WEBDAV_URL  = os.environ.get("WEBDAV_URL",  "http://joplin-webdav:80")
WEBDAV_USER = os.environ.get("WEBDAV_USER", "admin")
WEBDAV_PASS = os.environ.get("WEBDAV_PASS", "admin")

def webdav_auth():
    token = base64.b64encode(f"{WEBDAV_USER}:{WEBDAV_PASS}".encode()).decode()
    return {"Authorization": f"Basic {token}", "Depth": "1"}

@app.get("/api/disk")
def disk_info():
    total, used, free = shutil.disk_usage("/")
    return {
        "total_gb": round(total / 1e9, 1),
        "used_gb":  round(used  / 1e9, 1),
        "free_gb":  round(free  / 1e9, 1),
        "percent":  round(used / total * 100, 1),
    }

@app.get("/api/files")
def list_files(path: str = "/"):
    try:
        url = WEBDAV_URL.rstrip("/") + "/" + path.lstrip("/")
        req = Request(url, method="PROPFIND", headers=webdav_auth())
        with urlopen(req, timeout=5) as resp:
            body = resp.read()
        root = ET.fromstring(body)
        ns = {"d": "DAV:"}
        items = []
        for response in root.findall("d:response", ns):
            href = response.findtext("d:href", namespaces=ns) or ""
            name = href.rstrip("/").split("/")[-1]
            if not name or name == path.strip("/"):
                continue
            is_dir = response.find(".//d:collection", ns) is not None
            size_el = response.findtext(".//d:getcontentlength", namespaces=ns)
            size = int(size_el) if size_el else 0
            modified = response.findtext(".//d:getlastmodified", namespaces=ns) or ""
            items.append({
                "name": name,
                "is_dir": is_dir,
                "size": size,
                "modified": modified[:16] if modified else "",
                "path": href,
            })
        items.sort(key=lambda x: (not x["is_dir"], x["name"].lower()))
        return {"items": items, "path": path}
    except Exception as e:
        return {"items": [], "path": path, "error": str(e)}

@app.get("/", response_class=HTMLResponse)
def index():
    with open(os.path.join(os.path.dirname(__file__), "index.html"), encoding="utf-8") as f:
        return f.read()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=7777, reload=False)
