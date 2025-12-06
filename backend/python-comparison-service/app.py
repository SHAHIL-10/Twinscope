# backend/comparison/app.py
from fastapi import FastAPI
from pydantic import BaseModel
import base64, io, json
from PIL import Image
import numpy as np
import cv2
from skimage.metrics import structural_similarity as ssim
import PyPDF2
from docx import Document
import difflib

app = FastAPI()

class CompareRequest(BaseModel):
    type: str                  # 'image' or 'document'
    file1: str                 # base64 (for image) or path/text (for docs)
    file2: str

def b64_to_cv2_img(b64str):
    b = base64.b64decode(b64str)
    img = Image.open(io.BytesIO(b)).convert("RGB")
    arr = np.array(img)
    return cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)

def compute_image_similarity(b64_1, b64_2):
    img1 = b64_to_cv2_img(b64_1)
    img2 = b64_to_cv2_img(b64_2)
    # resize to same width
    tw = 800
    def resize_keep(img, tw):
        h,w = img.shape[:2]
        scale = tw / float(w)
        return cv2.resize(img, (tw, int(h*scale)))
    i1 = resize_keep(img1, tw)
    i2 = resize_keep(img2, tw)
    g1 = cv2.cvtColor(i1, cv2.COLOR_BGR2GRAY)
    g2 = cv2.cvtColor(i2, cv2.COLOR_BGR2GRAY)
    min_h = min(g1.shape[0], g2.shape[0])
    g1c = g1[:min_h, :]
    g2c = g2[:min_h, :]
    score, diff = ssim(g1c, g2c, full=True)
    # histogram similarity
    hist1 = cv2.calcHist([i1], [0,1,2], None, [8,8,8], [0,256,0,256,0,256])
    hist2 = cv2.calcHist([i2], [0,1,2], None, [8,8,8], [0,256,0,256,0,256])
    cv2.normalize(hist1, hist1)
    cv2.normalize(hist2, hist2)
    hist_sim = float(cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL))
    return {"ssim": float(score), "histogram_similarity": hist_sim}

def extract_text_from_pdf_base64(b64):
    b = base64.b64decode(b64)
    reader = PyPDF2.PdfReader(io.BytesIO(b))
    txt = ""
    for p in reader.pages:
        txt += p.extract_text() or ""
    return txt

def extract_text_from_docx_base64(b64):
    b = base64.b64decode(b64)
    # Write to BytesIO and use python-docx
    tmp = io.BytesIO(b)
    doc = Document(tmp)
    txt = "\n".join([p.text for p in doc.paragraphs])
    return txt

def compute_text_similarity(t1, t2):
    ratio = difflib.SequenceMatcher(None, t1, t2).ratio()
    return float(ratio)

@app.post("/compare")
async def compare(req: CompareRequest):
    try:
        if req.type == "image":
            # file1/file2 are base64 images
            imgres = compute_image_similarity(req.file1, req.file2)
            # convert ssim into percentage
            imgres['ssim_pct'] = round(imgres['ssim'] * 100, 2)
            imgres['hist_pct'] = round(imgres['histogram_similarity'] * 100, 2)
            return {"type": "image", "image_result": imgres}

        elif req.type == "document":
            # To keep simple: we expect either plain text (raw) or base64 PDFs/DOCX
            def get_text(x):
                # Heuristics: if it's clearly base64 (contains many '=' at end or long), try PDF/DOCX extraction
                if isinstance(x, str) and len(x) > 200 and "=" in x:
                    # try PDF then docx else return raw decode
                    try:
                        return extract_text_from_pdf_base64(x)
                    except Exception:
                        try:
                            return extract_text_from_docx_base64(x)
                        except Exception:
                            try:
                                return base64.b64decode(x).decode('utf-8', errors='ignore')
                            except:
                                return ""
                else:
                    return x or ""
            t1 = get_text(req.file1)
            t2 = get_text(req.file2)
            sim = compute_text_similarity(t1, t2)
            return {"type": "document", "text_similarity": sim, "text_similarity_pct": round(sim*100,2)}
        else:
            return {"error": "unsupported type"}
    except Exception as e:
        return {"error": str(e)}
