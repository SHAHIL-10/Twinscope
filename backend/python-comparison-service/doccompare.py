import sys
import json
import PyPDF2
from docx import Document
import difflib

def read_text(file_path):
    text = ""
    if file_path.lower().endswith(".pdf"):
        with open(file_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                text += page.extract_text() or ""
    elif file_path.lower().endswith(".docx"):
        doc = Document(file_path)
        for para in doc.paragraphs:
            text += para.text + "\n"
    else:
        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read()
    return text

if len(sys.argv) != 3:
    print(json.dumps({"error": "Two document paths required"}))
    sys.exit(1)

text1 = read_text(sys.argv[1])
text2 = read_text(sys.argv[2])

similarity = difflib.SequenceMatcher(None, text1, text2).ratio()
result = {"type": "document", "similarity": round(similarity * 100, 2)}

print(json.dumps(result))
