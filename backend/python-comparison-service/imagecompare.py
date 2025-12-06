import cv2
import sys
import json
from skimage.metrics import structural_similarity as ssim

if len(sys.argv) != 3:
    print(json.dumps({"error": "Two image paths required"}))
    sys.exit(1)

img1 = cv2.imread(sys.argv[1])
img2 = cv2.imread(sys.argv[2])

if img1 is None or img2 is None:
    print(json.dumps({"error": "Could not read images"}))
    sys.exit(1)

img1_gray = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
img2_gray = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)

score, _ = ssim(img1_gray, img2_gray, full=True)
result = {"type": "image", "similarity": round(score * 100, 2)}

print(json.dumps(result))
