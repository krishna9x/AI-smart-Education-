"""
seed_image_video_processing.py — Populates rich Image & Video Processing,
Computer Vision, and Video Analytics courses, chapters, video lessons,
quizzes, study materials, and exams into SmartEdu LMS database.
"""
import sys
import os
import re
from datetime import datetime, timezone

sys.path.insert(0, '.')

from app import app
from models import (
    db, Course, Chapter, Lesson, LessonVideo, LessonQuiz,
    User, StudyMaterial, Exam, Question
)

def slugify(text):
    text = text.lower()
    text = re.sub(r'[^a-z0-9]+', '-', text)
    return text.strip('-')[:100]

def seed_image_and_video_processing():
    with app.app_context():
        print("Starting Image and Video Processing ecosystem population...")
        
        # Get or assign faculty
        faculty = User.query.filter_by(role='teacher').first()
        if not faculty:
            faculty = User.query.filter_by(role='admin').first()
        faculty_id = faculty.id if faculty else 1

        # =========================================================================
        # 1. FLAGSHIP COURSES DEFINITION
        # =========================================================================
        courses_data = [
            {
                "title": "Digital Image Processing (DIP) - Fundamentals & Algorithms",
                "slug": "digital-image-processing-dip-mastery",
                "category": "Image & Video Processing",
                "discipline": "Computer Science",
                "level": "Intermediate",
                "duration_hours": 35,
                "description": "Comprehensive academic & industry course on Digital Image Processing (DIP): Spatial & Frequency domain processing, 2D Convolution, Histogram Equalization, Canny Edge Detection, Morphological Operations, Fourier Transforms, and Image Restoration.",
                "chapters": [
                    {
                        "title": "Module 1: Foundations of Digital Images & Spatial Domain",
                        "lessons": [
                            {
                                "title": "Image Representation, Sampling, Quantization & Color Models (RGB, HSV, YCbCr)",
                                "duration_mins": 25,
                                "video_id": "oXlwWbU8l2o",
                                "alt_videos": [
                                    {"video_id": "1_sbWb6P_kY", "title": "Digital Image Processing in Hindi - Lecture 1", "channel": "Gate Smashers", "lang": "hi"},
                                    {"video_id": "WQeoO7MI0Bs", "title": "Color Spaces and Channels in Computer Vision", "channel": "freeCodeCamp", "lang": "en"}
                                ],
                                "content": """### Digital Image Representation & Color Spaces
An image is represented mathematically as a 2D continuous function $f(x, y)$, where $x$ and $y$ are spatial coordinates and the amplitude of $f$ is intensity or gray level.

#### Sampling & Quantization
1. **Sampling:** Digitization of spatial coordinate values $(x, y)$ into a discrete matrix of size $M \\times N$.
2. **Quantization:** Digitization of continuous amplitude/intensity values into discrete levels $L = 2^k$ (for an 8-bit image, $L = 256$, values $0$ to $255$).

#### Color Space Models
- **RGB Model:** Additive color model with Red, Green, Blue channels.
- **HSV Model:** Hue (dominant wavelength), Saturation (purity), Value (brightness). Ideal for color-based object segmentation because illumination (Value) is decoupled from color identity.
- **YCbCr Model:** Separates luminance ($Y$) from chrominance ($Cb, Cr$), heavily utilized in JPEG compression and video broadcasting standards.

```python
import cv2

# Load image in BGR and convert to RGB and HSV
img_bgr = cv2.imread('sample.jpg')
img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
img_hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
print(f"Dimensions: {img_rgb.shape}, Channels: {img_rgb.shape[2]}")
```""",
                                "quiz": {
                                    "question": "Which color space separates illumination/intensity completely from chromatic information, making it ideal for color segmentation?",
                                    "a": "RGB", "b": "HSV / HSL", "c": "CMYK", "d": "Grayscale",
                                    "correct": "B",
                                    "explanation": "In HSV (Hue, Saturation, Value), the Value (V) component models illumination independently, allowing Hue (H) to represent chromatic color regardless of lighting changes."
                                }
                            },
                            {
                                "title": "Spatial Point Operations, Contrast Stretching & Gamma Transformation",
                                "duration_mins": 28,
                                "video_id": "1_sbWb6P_kY",
                                "alt_videos": [
                                    {"video_id": "QfU11Y5rAfs", "title": "Point Operations & Intensity Transformations", "channel": "First Principles of CV", "lang": "en"}
                                ],
                                "content": """### Spatial Domain Point Processing
Point processing applies a mapping function $s = T(r)$ to individual pixel intensities $r$ to produce enhanced output intensities $s$.

#### 1. Image Negative
$$s = L - 1 - r$$
Used for enhancing white or grey details embedded in dark regions, common in medical radiography and mammograms.

#### 2. Log Transformation
$$s = c \\cdot \\log(1 + r)$$
Maps a narrow range of low grey-level values into a wider range of output levels. Widely used for expanding the dynamic range of Fourier spectrums.

#### 3. Power-Law (Gamma) Transformation
$$s = c \\cdot r^\\gamma$$
- $\\gamma < 1$: Expands dark intensity regions (brightens shadow detail).
- $\\gamma > 1$: Compresses dark regions and highlights bright regions.

```python
import cv2
import numpy as np

# Apply Gamma Correction
gamma = 0.5 # Brighten shadows
inv_gamma = 1.0 / gamma
table = np.array([((i / 255.0) ** inv_gamma) * 255 for i in np.arange(0, 256)]).astype("uint8")
enhanced_img = cv2.LUT(img_bgr, table)
```""",
                                "quiz": {
                                    "question": "What is the primary effect of applying a Power-Law (Gamma) transformation with gamma < 1 on a dark image?",
                                    "a": "Inverts the entire image colors",
                                    "b": "Expands dark pixel intensities, brightening shadow details",
                                    "c": "Darkens the highlights while keeping shadows constant",
                                    "d": "Blurs the high frequency edges",
                                    "correct": "B",
                                    "explanation": "When gamma < 1, the curve maps a narrow range of dark input values into a wider range of brighter output values, brightening shadows."
                                }
                            },
                            {
                                "title": "Histogram Equalization & Specification Algorithms",
                                "duration_mins": 30,
                                "video_id": "QfU11Y5rAfs",
                                "alt_videos": [
                                    {"video_id": "oXlwWbU8l2o", "title": "Contrast Enhancement with Histogram Equalization", "channel": "freeCodeCamp", "lang": "en"}
                                ],
                                "content": """### Histogram Equalization
The histogram of an image shows the frequency of occurrence of each intensity level $r_k$. Histogram Equalization stretches the dynamic range of the histogram uniformly across the full spectrum $[0, L-1]$.

#### Transformation Function
$$s_k = T(r_k) = (L - 1) \\sum_{j=0}^{k} p_r(r_j) = (L - 1) \\sum_{j=0}^{k} \\frac{n_j}{MN}$$
Where $p_r(r_j)$ is the probability density function (PDF) and the sum computes the Cumulative Distribution Function (CDF).

#### CLAHE (Contrast Limited Adaptive Histogram Equalization)
Global histogram equalization can over-amplify noise in relatively uniform regions. CLAHE computes equalization on localized image tiles ($8 \\times 8$ grid) and clips local contrast gradients.

```python
# Standard Global Equalization vs CLAHE
gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
global_eq = cv2.equalizeHist(gray)

clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
clahe_eq = clahe.apply(gray)
```""",
                                "quiz": {
                                    "question": "Why is CLAHE preferred over Global Histogram Equalization in medical imaging?",
                                    "a": "It reduces resolution to save memory",
                                    "b": "It prevents noise over-amplification by clipping localized contrast in small tiles",
                                    "c": "It only works on 3-channel RGB images",
                                    "d": "It removes all high-frequency edges",
                                    "correct": "B",
                                    "explanation": "CLAHE limits contrast amplification within localized tiles, avoiding the harsh noise amplification common in global equalization."
                                }
                            }
                        ]
                    },
                    {
                        "title": "Module 2: Spatial Filtering & Neighborhood Processing",
                        "lessons": [
                            {
                                "title": "2D Spatial Convolution & Smoothing Filters (Box, Gaussian, Median)",
                                "duration_mins": 32,
                                "video_id": "iaSUYvm42dY",
                                "alt_videos": [
                                    {"video_id": "WQeoO7MI0Bs", "title": "Spatial Convolution Kernels Explained", "channel": "freeCodeCamp", "lang": "en"}
                                ],
                                "content": """### 2D Spatial Filtering & Convolution
Spatial filtering operates directly on pixels within a neighborhood defined by a kernel $w$ of size $m \\times n$:
$$g(x, y) = \\sum_{s=-a}^{a} \\sum_{t=-b}^{b} w(s, t) \\, f(x+s, y+t)$$

#### Smoothing Filters:
1. **Averaging / Box Filter:** Every element has equal weight $1/(m \\cdot n)$. Blurs sharp details and reduces random noise.
2. **Gaussian Filter:** Pixels closer to the center have greater weights according to 2D Gaussian distribution:
   $$G(x, y) = \\frac{1}{2\\pi\\sigma^2} e^{-\\frac{x^2+y^2}{2\\sigma^2}}$$
3. **Median Filter:** Non-linear filter that replaces the center pixel with the median of neighboring pixels. Exceptionally effective against impulse noise ('salt-and-pepper' noise) without blurring sharp step edges!

```python
# Applying spatial smoothing filters in OpenCV
box_blur = cv2.blur(gray, (5, 5))
gaussian_blur = cv2.GaussianBlur(gray, (5, 5), sigmaX=1.5)
median_blur = cv2.medianBlur(gray, 5) # Best for salt & pepper noise
```""",
                                "quiz": {
                                    "question": "Which spatial filter is most effective at completely removing impulse (salt-and-pepper) noise without blurring edges?",
                                    "a": "Box averaging filter",
                                    "b": "Laplacian filter",
                                    "c": "Median filter",
                                    "d": "High-pass Gaussian filter",
                                    "correct": "C",
                                    "explanation": "Median filtering is a non-linear rank-order filter that completely replaces outlier impulse values with median neighborhood values while preserving edge boundaries."
                                }
                            },
                            {
                                "title": "Edge Detection Operators (Sobel, Prewitt, Laplacian & Canny)",
                                "duration_mins": 35,
                                "video_id": "iaSUYvm42dY",
                                "alt_videos": [
                                    {"video_id": "oXlwWbU8l2o", "title": "Canny Edge Detection Deep Dive", "channel": "freeCodeCamp", "lang": "en"},
                                    {"video_id": "1_sbWb6P_kY", "title": "Sobel and Prewitt Operators in Hindi", "channel": "Gate Smashers", "lang": "hi"}
                                ],
                                "content": """### Edge Detection Operators
Edges correspond to sharp intensity discontinuities. First derivatives produce extrema at edges, while second derivatives produce zero-crossings.

#### 1. Sobel Gradient Operator
Computes approximations of horizontal ($G_x$) and vertical ($G_y$) gradients:
$$G_x = \\begin{bmatrix} -1 & 0 & 1 \\\\ -2 & 0 & 2 \\\\ -1 & 0 & 1 \\end{bmatrix}, \\quad G_y = \\begin{bmatrix} -1 & -2 & -1 \\\\ 0 & 0 & 0 \\\\ 1 & 2 & 1 \\end{bmatrix}$$
Gradient magnitude: $M(x, y) = \\sqrt{G_x^2 + G_y^2}$, Direction: $\\theta = \\arctan(G_y / G_x)$.

#### 2. Canny Edge Detector (Optimal Edge Detector)
1. **Gaussian Smoothing:** Suppress high-frequency sensor noise.
2. **Gradient Calculation:** Compute magnitude and angle using Sobel.
3. **Non-Maximum Suppression (NMS):** Thin edges to 1-pixel width by suppressing non-peak pixels along gradient direction.
4. **Hysteresis Dual-Thresholding:** High ($T_h$) and Low ($T_l$) thresholds to link strong and weak connected edges.

```python
# Canny Edge Detection
edges = cv2.Canny(gray, threshold1=50, threshold2=150)
```""",
                                "quiz": {
                                    "question": "What is the purpose of Non-Maximum Suppression (NMS) in the Canny Edge Detection pipeline?",
                                    "a": "To invert image colors",
                                    "b": "To thin multi-pixel wide edge ridges into crisp 1-pixel wide contours",
                                    "c": "To convert the image to frequency domain",
                                    "d": "To calculate the Fourier transform",
                                    "correct": "B",
                                    "explanation": "Non-Maximum Suppression inspects the gradient magnitude along the gradient direction and sets all non-peak pixels to zero, yielding 1-pixel-wide thin edges."
                                }
                            }
                        ]
                    },
                    {
                        "title": "Module 3: Frequency Domain Processing & Morphology",
                        "lessons": [
                            {
                                "title": "2D Discrete Fourier Transform (DFT) & Morphological Operations",
                                "duration_mins": 30,
                                "video_id": "1_sbWb6P_kY",
                                "alt_videos": [
                                    {"video_id": "oXlwWbU8l2o", "title": "Morphological Operations: Dilation and Erosion", "channel": "freeCodeCamp", "lang": "en"}
                                ],
                                "content": """### Frequency Domain & Morphological Processing

#### 2D Discrete Fourier Transform (DFT)
Converts spatial domain image into spatial frequencies:
$$F(u, v) = \\sum_{x=0}^{M-1} \\sum_{y=0}^{N-1} f(x, y) \\, e^{-j 2\\pi (\\frac{ux}{M} + \\frac{vy}{N})}$$
- Low frequencies: Smooth background and slowly changing intensity areas.
- High frequencies: Sharp edges, fine textures, and noise.

#### Morphological Operators
Non-linear operations processing image shape geometry using a structuring element (kernel):
1. **Dilation ($A \\oplus B$):** Expands foreground boundaries, fills small holes and gaps.
2. **Erosion ($A \\ominus B$):** Shrinks foreground boundaries, removes small isolated noise protrusions.
3. **Opening ($A \\circ B = (A \\ominus B) \\oplus B$):** Erosion followed by dilation; eliminates isolated noise without altering object size.
4. **Closing ($A \\bullet B = (A \\oplus B) \\ominus B$):** Dilation followed by erosion; bridges narrow breaks and fills interior holes.

```python
kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
dilated = cv2.dilate(binary_img, kernel, iterations=1)
eroded = cv2.erode(binary_img, kernel, iterations=1)
opened = cv2.morphologyEx(binary_img, cv2.MORPH_OPEN, kernel)
closed = cv2.morphologyEx(binary_img, cv2.MORPH_CLOSE, kernel)
```""",
                                "quiz": {
                                    "question": "What is the sequence of operations in Morphological Opening?",
                                    "a": "Dilation followed by Erosion",
                                    "b": "Erosion followed by Dilation",
                                    "c": "Sobel filtering followed by thresholding",
                                    "d": "Gaussian blur followed by sharpening",
                                    "correct": "B",
                                    "explanation": "Morphological Opening is defined as Erosion followed by Dilation ($A \\circ B = (A \\ominus B) \\oplus B$). It removes small noise specks while preserving overall object geometry."
                                }
                            }
                        ]
                    }
                ]
            },

            # ── COURSE 2: COMPUTER VISION & PYTORCH ──────────────────────────────
            {
                "title": "Computer Vision with OpenCV & PyTorch Masterclass",
                "slug": "computer-vision-opencv-pytorch-masterclass",
                "category": "Computer Vision",
                "discipline": "Computer Science",
                "level": "Intermediate",
                "duration_hours": 42,
                "description": "Production-grade Computer Vision with Python, OpenCV and PyTorch. Master Convolutional Neural Networks (CNNs), ResNets, Real-Time YOLOv8/v11 Object Detection, Semantic Segmentation (U-Net), Face Tracking, and Pose Estimation.",
                "chapters": [
                    {
                        "title": "Module 1: Feature Detection & Modern Object Detection (YOLO)",
                        "lessons": [
                            {
                                "title": "Feature Descriptors (SIFT, ORB) & Homography Matching",
                                "duration_mins": 30,
                                "video_id": "WQeoO7MI0Bs",
                                "alt_videos": [
                                    {"video_id": "ag3DLKsl2vk", "title": "ORB Feature Matching with OpenCV", "channel": "Murtaza Workshop", "lang": "en"}
                                ],
                                "content": """### Feature Detection & Descriptor Matching
Local features describe keypoints invariant to scale, rotation, illumination, and affine transformations.

#### Keypoint Detectors
- **SIFT (Scale-Invariant Feature Transform):** Detects extrema in Difference of Gaussians (DoG) space across multiple scales. 128-dimensional descriptor vector.
- **ORB (Oriented FAST and Rotated BRIEF):** Fast, patent-free alternative computing binary descriptors. Ideal for real-time mobile and embedded robotics.

#### RANSAC & Homography Matrix
Homography ($H$) maps points from one planar surface view to another ($p' = H \\cdot p$). RANSAC eliminates outlier descriptor mismatches iteratively.

```python
orb = cv2.ORB_create(nfeatures=1000)
kp1, des1 = orb.detectAndCompute(img1, None)
kp2, des2 = orb.detectAndCompute(img2, None)

bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
matches = sorted(bf.match(des1, des2), key=lambda x: x.distance)
```""",
                                "quiz": {
                                    "question": "Why is the ORB feature descriptor often preferred over SIFT in real-time embedded vision systems?",
                                    "a": "ORB produces 3D color vectors",
                                    "b": "ORB is computationally orders of magnitude faster using binary BRIEF strings and FAST corners",
                                    "c": "ORB requires a GPU to run",
                                    "d": "SIFT cannot handle rotation",
                                    "correct": "B",
                                    "explanation": "ORB utilizes FAST keypoints and binary BRIEF descriptors, which can be matched using ultra-fast hardware XOR Hamming distance instructions."
                                }
                            },
                            {
                                "title": "Real-Time Object Detection: YOLOv8 / YOLOv11 Architecture & Inference",
                                "duration_mins": 38,
                                "video_id": "ag3DLKsl2vk",
                                "alt_videos": [
                                    {"video_id": "9sMexPr_VvM", "title": "YOLO Object Detection in Hindi", "channel": "CodeWithHarry Hindi", "lang": "hi"}
                                ],
                                "content": """### YOLO (You Only Look Once) Architecture
Unlike two-stage detectors (Faster R-CNN) that generate region proposals first, YOLO frames object detection as a single regression problem from full image pixels to bounding box coordinates and class probabilities.

#### Modern YOLO Pipeline:
1. **Backbone:** CSPDarknet / C2f blocks extracting rich multi-scale spatial representations.
2. **Neck:** Path Aggregation Network (PANet) fusing low-level localization cues with high-level semantic features.
3. **Head:** Anchor-free decoupled head predicting classification scores and regression offsets independently.
4. **Loss Function:** Distribution Focal Loss (DFL) and Complete IoU (CIoU) loss.

```python
from ultralytics import YOLO

# Load pre-trained model and run real-time inference
model = YOLO('yolov8n.pt') # nano weights
results = model('camera_stream.mp4', conf=0.45)
for r in results:
    boxes = r.boxes.xyxy.cpu().numpy()
    classes = r.boxes.cls.cpu().numpy()
    confidences = r.boxes.conf.cpu().numpy()
```""",
                                "quiz": {
                                    "question": "What is the primary advantage of single-stage detectors like YOLO over two-stage detectors like Faster R-CNN?",
                                    "a": "Zero memory usage",
                                    "b": "Real-time high inference speeds by predicting bounding boxes directly in a single forward pass",
                                    "c": "They do not require labeled training data",
                                    "d": "They only work on black-and-white photos",
                                    "correct": "B",
                                    "explanation": "YOLO predicts bounding boxes and class scores simultaneously in a single forward pass without a separate region proposal network, achieving 60-140+ FPS."
                                }
                            }
                        ]
                    },
                    {
                        "title": "Module 2: Deep Learning Vision & Semantic Segmentation",
                        "lessons": [
                            {
                                "title": "Semantic & Instance Segmentation (U-Net & Mask R-CNN)",
                                "duration_mins": 35,
                                "video_id": "aircAruvnKk",
                                "alt_videos": [
                                    {"video_id": "WQeoO7MI0Bs", "title": "Image Segmentation Architectures", "channel": "freeCodeCamp", "lang": "en"}
                                ],
                                "content": """### Semantic vs Instance Segmentation
- **Classification:** Identifies what is in an image (e.g. 'car').
- **Object Detection:** Locates objects with 2D bounding boxes $(x, y, w, h)$.
- **Semantic Segmentation:** Classifies every pixel into a category without distinguishing between separate instances of the same object class.
- **Instance Segmentation:** Classifies every pixel and separates overlapping individual instances (e.g., distinguishing Car #1 from Car #2).

#### U-Net Architecture
Features an encoder contracting path to capture context and a symmetric decoder expanding path with **skip connections** that transfer high-resolution spatial feature maps directly to decoder stages, preserving precise pixel boundaries.

```python
import torch
import torch.nn as nn

class DoubleConv(nn.Module):
    def __init__(self, in_c, out_c):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv2d(in_c, out_c, 3, padding=1),
            nn.BatchNorm2d(out_c),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_c, out_c, 3, padding=1),
            nn.BatchNorm2d(out_c),
            nn.ReLU(inplace=True)
        )
    def forward(self, x): return self.conv(x)
```""",
                                "quiz": {
                                    "question": "What is the critical role of Skip Connections in the U-Net segmentation architecture?",
                                    "a": "To bypass activation functions",
                                    "b": "To forward high-resolution fine spatial location details from encoder to decoder",
                                    "c": "To decrease the number of parameters to zero",
                                    "d": "To force binary grayscale output",
                                    "correct": "B",
                                    "explanation": "Skip connections concatenate high-resolution feature maps from contracting encoder layers directly into expanding decoder layers, retaining localized spatial details lost during pooling."
                                }
                            }
                        ]
                    }
                ]
            },

            # ── COURSE 3: DIGITAL VIDEO PROCESSING & ANALYTICS ───────────────────
            {
                "title": "Digital Video Processing & Real-Time Video Analytics",
                "slug": "digital-video-processing-video-analytics",
                "category": "Image & Video Processing",
                "discipline": "Computer Science",
                "level": "Advanced",
                "duration_hours": 36,
                "description": "Master digital video streaming standards, compression codecs (H.264, HEVC, AV1), Optical Flow algorithms (Lucas-Kanade, Farneback), DeepSORT multi-object tracking, background modeling, and video surveillance AI.",
                "chapters": [
                    {
                        "title": "Module 1: Video Fundamentals, Codecs & Compression Standards",
                        "lessons": [
                            {
                                "title": "Digital Video Architecture: Color Subsampling, I/P/B Frames & H.264/HEVC",
                                "duration_mins": 32,
                                "video_id": "r_2mPq-3WzY",
                                "alt_videos": [
                                    {"video_id": "Kq0sXG3nU88", "title": "Video Compression & Formats in Hindi", "channel": "Geeky Shows Hindi", "lang": "hi"}
                                ],
                                "content": """### Video Compression & Codec Architectures
A raw 1080p video at 60 FPS requires over $3 \\text{ Gbps}$ of bandwidth ($1920 \\times 1080 \\times 3 \\times 8 \\times 60$). Compression standards exploit spatial (intra-frame) and temporal (inter-frame) redundancies.

#### 1. Chroma Subsampling
Human vision is significantly more sensitive to brightness (luminance $Y$) than to color (chrominance $Cb, Cr$):
- **4:4:4:** Full resolution chroma (uncompressed).
- **4:2:2:** Half horizontal chroma resolution.
- **4:2:0:** Half horizontal and half vertical chroma resolution (50% data reduction with almost zero perceptual loss).

#### 2. Group of Pictures (GOP) Frame Types
- **I-Frames (Intra):** Fully self-contained reference frames encoded like static JPEG images. Anchor points for seeking.
- **P-Frames (Predicted):** Encodes only changes/motion vectors relative to the preceding I or P frame.
- **B-Frames (Bi-directional):** Encodes changes interpolated between both preceding and subsequent frames, achieving maximum compression efficiency.

```python
# Video capture and frame decoding with OpenCV
cap = cv2.VideoCapture('traffic_stream.mp4')
fps = cap.get(cv2.CAP_PROP_FPS)
width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
print(f"Video Stream: {width}x{height} @ {fps} FPS")
```""",
                                "quiz": {
                                    "question": "In H.264 video encoding, which frame type achieves the highest compression ratio by referencing both past and future frames?",
                                    "a": "I-Frame (Intra-coded)",
                                    "b": "B-Frame (Bi-directional predicted)",
                                    "c": "P-Frame (Predicted)",
                                    "d": "Keyframe",
                                    "correct": "B",
                                    "explanation": "B-frames utilize bidirectional motion estimation, referencing both previous and forward anchor frames to store minimal residual motion vectors."
                                }
                            },
                            {
                                "title": "Background Subtraction & Real-Time Motion Detection (MOG2)",
                                "duration_mins": 28,
                                "video_id": "Kq0sXG3nU88",
                                "alt_videos": [
                                    {"video_id": "r_2mPq-3WzY", "title": "Background Modeling Algorithms", "channel": "Branch Education", "lang": "en"}
                                ],
                                "content": """### Background Modeling & Motion Segmentation
Detecting moving foreground objects against a stationary or dynamic background is fundamental to surveillance systems.

#### Background Subtraction Algorithms
1. **Frame Differencing:** Computes $|I_t - I_{t-1}|$. Highly sensitive to camera noise and fails when objects stop moving.
2. **Mixture of Gaussians (MOG2):** Models every pixel color distribution as a mixture of $K$ Gaussian distributions. Dynamically adapts to varying lighting and background oscillations (e.g. waving tree leaves, water ripples).

```python
# Real-time background subtraction
subtractor = cv2.createBackgroundSubtractorMOG2(history=500, varThreshold=16, detectShadows=True)

while cap.isOpened():
    ret, frame = cap.read()
    if not ret: break
    fg_mask = subtractor.apply(frame) # Binary foreground mask (255=foreground, 127=shadow, 0=background)
```""",
                                "quiz": {
                                    "question": "Why is Mixture of Gaussians (MOG2) superior to simple frame differencing in security video feeds?",
                                    "a": "It can adapt to slow lighting shifts and periodic background motion like moving foliage",
                                    "b": "It eliminates the need for video cameras",
                                    "c": "It forces videos to run at 120 FPS",
                                    "d": "It only detects human faces",
                                    "correct": "A",
                                    "explanation": "MOG2 maintains multiple Gaussian models per pixel, enabling it to distinguish repetitive natural background fluctuations (like trees waving) from genuine moving targets."
                                }
                            }
                        ]
                    },
                    {
                        "title": "Module 2: Optical Flow & Multi-Object Tracking (DeepSORT)",
                        "lessons": [
                            {
                                "title": "Optical Flow Estimation: Lucas-Kanade & Gunnar Farneback Algorithms",
                                "duration_mins": 35,
                                "video_id": "bVn9L3vK1xQ",
                                "alt_videos": [
                                    {"video_id": "98de4GgnSbg", "title": "Optical Flow Vectors in Video Analytics", "channel": "Computer Vision Foundation", "lang": "en"}
                                ],
                                "content": """### Optical Flow & Motion Vector Fields
Optical flow is the pattern of apparent motion of image objects between consecutive video frames caused by object or camera movement.

#### Brightness Constancy Assumption:
$$I(x, y, t) = I(x + \\Delta x, y + \\Delta y, t + \\Delta t)$$
Taylor series expansion yields the Optical Flow Constraint Equation:
$$f_x u + f_y v + f_t = 0$$

#### Algorithms:
- **Lucas-Kanade (Sparse Optical Flow):** Assumes flow is constant within a small spatial neighborhood of keypoints (e.g., Shi-Tomasi corners).
- **Gunnar Farneback (Dense Optical Flow):** Computes motion vectors for *every single pixel* in the video frame, generating full motion heatmap fields.

```python
# Dense Optical Flow using Gunnar Farneback
prev_gray = cv2.cvtColor(prev_frame, cv2.COLOR_BGR2GRAY)
curr_gray = cv2.cvtColor(curr_frame, cv2.COLOR_BGR2GRAY)
flow = cv2.calcOpticalFlowFarneback(prev_gray, curr_gray, None, 0.5, 3, 15, 3, 5, 1.2, 0)
mag, ang = cv2.cartToPolar(flow[..., 0], flow[..., 1])
```""",
                                "quiz": {
                                    "question": "What fundamental assumption underlies the standard Optical Flow Constraint Equation?",
                                    "a": "Camera resolution is always infinite",
                                    "b": "Brightness Constancy: pixel intensity of a point remains unchanged across consecutive frames",
                                    "c": "All moving objects are spherical",
                                    "d": "Frame rate must exceed 100 FPS",
                                    "correct": "B",
                                    "explanation": "The Optical Flow equation relies on the Brightness Constancy Assumption: $I(x, y, t) = I(x+\\Delta x, y+\\Delta y, t+\\Delta t)$, meaning an object's intensity is locally invariant over short time steps."
                                }
                            },
                            {
                                "title": "Multi-Object Tracking (MOT): DeepSORT, Kalman Filtering & Re-ID",
                                "duration_mins": 36,
                                "video_id": "98de4GgnSbg",
                                "alt_videos": [
                                    {"video_id": "bVn9L3vK1xQ", "title": "DeepSORT Architecture Walkthrough", "channel": "Computer Vision AI", "lang": "en"}
                                ],
                                "content": """### Multi-Object Tracking (MOT) with DeepSORT
DeepSORT (Simple Online and Realtime Tracking with a Deep Association Metric) tracks multiple targets across video frames while maintaining consistent persistent IDs through occlusions.

#### Core Components:
1. **Kalman Filter:** Predicts target position and velocity state vector $[u, v, \\gamma, h, \\dot{x}, \\dot{y}, \\dot{\\gamma}, \\dot{h}]^T$ to anticipate bounding box positions in future frames.
2. **Hungarian Algorithm:** Solves the bipartite matching assignment problem between predicted tracks and incoming detections.
3. **Deep Re-ID Embedding Network:** Extracts 128-dimensional appearance feature vectors using a CNN. Matches identities using cosine appearance distance, preventing identity swaps when targets cross paths.

```python
# DeepSORT tracking matching pipeline
from deep_sort_realtime.deepsort_tracker import DeepSort
tracker = DeepSort(max_age=30, n_init=3)

# Inside video frame loop
tracks = tracker.update_tracks(raw_detections, frame=frame)
for track in tracks:
    if not track.is_confirmed(): continue
    track_id = track.track_id
    ltrb = track.to_ltrb() # Left, Top, Right, Bottom coords
```""",
                                "quiz": {
                                    "question": "What is the primary role of the Deep Re-ID (Re-Identification) network in DeepSORT?",
                                    "a": "To compress video files onto disk",
                                    "b": "To generate visual appearance embeddings so tracks survive occlusions and avoid identity swaps",
                                    "c": "To convert video to audio",
                                    "d": "To upscale 720p video to 4K",
                                    "correct": "B",
                                    "explanation": "The Re-ID CNN extracts visual feature vectors so that even if a person is temporarily occluded behind a pillar, their identity ID remains consistent when they emerge."
                                }
                            }
                        ]
                    }
                ]
            },

            # ── COURSE 4: GENERATIVE AI FOR IMAGES & VIDEO ───────────────────────
            {
                "title": "Generative AI for Images & Video: Diffusion & Sora Architectures",
                "slug": "generative-ai-images-video-diffusion-sora",
                "category": "Artificial Intelligence",
                "discipline": "Computer Science",
                "level": "Advanced",
                "duration_hours": 30,
                "description": "Explore cutting-edge generative computer vision: Denoising Diffusion Probabilistic Models (DDPM), Latent Diffusion (Stable Diffusion), ControlNet, Spacetime Patches, and Text-to-Video architectures like OpenAI Sora and CogVideoX.",
                "chapters": [
                    {
                        "title": "Module 1: Diffusion Models & Stable Diffusion Pipeline",
                        "lessons": [
                            {
                                "title": "Denoising Diffusion Probabilistic Models (DDPM) & Latent Diffusion",
                                "duration_mins": 35,
                                "video_id": "1CIpzeNxIhU",
                                "alt_videos": [
                                    {"video_id": "8bC_0fR2h2w", "title": "Stable Diffusion Architecture Explained", "channel": "Two Minute Papers", "lang": "en"},
                                    {"video_id": "X3GjA_0s91k", "title": "Diffusion Models in Hindi", "channel": "CampusX Hindi", "lang": "hi"}
                                ],
                                "content": """### Diffusion Models Architecture
Diffusion models generate high-fidelity images by reversing a gradual Gaussian noise addition process.

#### 1. Forward Process (Noising)
Adds small Gaussian noise according to variance schedule $\\beta_1, \\dots, \\beta_T$:
$$q(x_t | x_{t-1}) = \\mathcal{N}(x_t; \\sqrt{1 - \\beta_t} x_{t-1}, \\beta_t \\mathbf{I})$$

#### 2. Reverse Process (Denoising)
A neural network (typically a U-Net with cross-attention) learns to predict the noise $\\epsilon_\\theta(x_t, t)$ added at each step $t$:
$$p_\\theta(x_{t-1} | x_t) = \\mathcal{N}(x_{t-1}; \\mu_\\theta(x_t, t), \\Sigma_\\theta(x_t, t))$$

#### 3. Latent Diffusion (Stable Diffusion)
Operating directly in high-resolution pixel space is computationally prohibitive. Stable Diffusion uses a pre-trained **Variational Autoencoder (VAE)** to project images into a $4 \\times$ compressed latent space $\\mathcal{Z}$, running the diffusion process inside this compact latent representation. Text prompts are injected via **CLIP** text embeddings into cross-attention layers.

```python
from diffusers import StableDiffusionPipeline
import torch

pipe = StableDiffusionPipeline.from_pretrained("runwayml/stable-diffusion-v1-5", torch_dtype=torch.float16)
pipe = pipe.to("cuda")
image = pipe("Futuristic cybernetic neural laboratory, octane render 8k").images[0]
```""",
                                "quiz": {
                                    "question": "Why does Latent Diffusion (Stable Diffusion) perform the diffusion denoising process in latent space rather than pixel space?",
                                    "a": "Latent space is black and white",
                                    "b": "It reduces spatial dimensions by 4x to 8x, drastically lowering computational cost and VRAM usage while retaining perceptual quality",
                                    "c": "Pixel space cannot represent colors",
                                    "d": "Latent space does not require GPU",
                                    "correct": "B",
                                    "explanation": "By operating in a low-dimensional latent space encoded by a VAE, Stable Diffusion reduces computation by orders of magnitude while preserving fine visual details."
                                }
                            }
                        ]
                    },
                    {
                        "title": "Module 2: Video Generative Models & Spacetime Patches (Sora)",
                        "lessons": [
                            {
                                "title": "Text-to-Video Diffusion: Temporal Attention & Sora Spacetime Patches",
                                "duration_mins": 38,
                                "video_id": "8bC_0fR2h2w",
                                "alt_videos": [
                                    {"video_id": "1CIpzeNxIhU", "title": "Generative Video Modeling Principles", "channel": "Computerphile", "lang": "en"}
                                ],
                                "content": """### Text-to-Video Generative Modeling
Generating coherent video requires maintaining physical continuity across time (temporal coherence) in addition to high spatial photorealism.

#### Video Transformer Architecture (Sora & DiT):
1. **Spacetime Patches:** Analogous to tokens in LLMs, videos are compressed into 3D spacetime volumes ($T \\times H \\times W$) and unrolled into a sequence of spacetime patches.
2. **Diffusion Transformers (DiT):** Replaces standard convolution U-Nets with transformer backbones capable of scaling compute predictably.
3. **Temporal Attention Mechanisms:** Factorized spatial and temporal attention heads alternate between processing single-frame spatial geometry and cross-frame trajectory dynamics.

```python
# Conceptual video diffusion transformer pseudo-architecture
# Video Tensor: [Batch, Channels, Frames, Height, Width]
# Spacetime patchification -> [Batch, Patch_Seq_Length, Embedding_Dim]
```""",
                                "quiz": {
                                    "question": "What is the role of 'Spacetime Patches' in modern video generative models like Sora?",
                                    "a": "To delete broken frames",
                                    "b": "They act as visual tokens representing both spatial pixels and temporal duration in transformer sequences",
                                    "c": "They prevent video downloading",
                                    "d": "They convert videos into MP3 audio",
                                    "correct": "B",
                                    "explanation": "Spacetime patches discretize 3D video volumes into sequence tokens, enabling scalable transformer architectures to process video frames and temporal transitions uniformly."
                                }
                            }
                        ]
                    }
                ]
            },

            # ── COURSE 5: MEDICAL IMAGE PROCESSING & 3D VISION ───────────────────
            {
                "title": "Medical Image Processing & 3D Biomedical Vision",
                "slug": "medical-image-processing-biomedical-vision",
                "category": "Image & Video Processing",
                "discipline": "Computer Science",
                "level": "Intermediate",
                "duration_hours": 28,
                "description": "Biomedical image computing: CT & MRI reconstruction, DICOM medical standards, 3D voxel volume rendering, automated tumor and organ segmentation using 3D U-Net architectures.",
                "chapters": [
                    {
                        "title": "Module 1: Biomedical Modalities & DICOM 3D Processing",
                        "lessons": [
                            {
                                "title": "Medical Imaging Modalities (CT, MRI) & DICOM Standards",
                                "duration_mins": 30,
                                "video_id": "oXlwWbU8l2o",
                                "alt_videos": [
                                    {"video_id": "WQeoO7MI0Bs", "title": "Medical Imaging Systems Overview", "channel": "freeCodeCamp", "lang": "en"}
                                ],
                                "content": """### Biomedical Imaging Modalities & Standards
Medical imaging spans diverse physical capture phenomena:
- **Computed Tomography (CT):** Measures X-ray attenuation coefficients calibrated in **Hounsfield Units (HU)**: Air = $-1000$ HU, Water = $0$ HU, Dense Bone = $+1000$ HU.
- **Magnetic Resonance Imaging (MRI):** Measures nuclear magnetic resonance of hydrogen protons under strong magnetic fields ($T_1$, $T_2$, and FLAIR weighted sequences).

#### DICOM Standard (Digital Imaging and Communications in Medicine)
DICOM files (`.dcm`) encapsulate patient metadata, modality parameters, slice thickness, spacing, and multi-slice 16-bit voxel intensity arrays.

```python
import pydicom
import numpy as np

# Reading a medical DICOM slice
ds = pydicom.dcmread('brain_mri.dcm')
pixel_array = ds.pixel_array
intercept = ds.RescaleIntercept if hasattr(ds, 'RescaleIntercept') else 0
slope = ds.RescaleSlope if hasattr(ds, 'RescaleSlope') else 1
hu_array = pixel_array * slope + intercept
```""",
                                "quiz": {
                                    "question": "In Computed Tomography (CT) imaging, what Hounsfield Unit (HU) value corresponds to pure water?",
                                    "a": "-1000 HU",
                                    "b": "0 HU",
                                    "c": "+1000 HU",
                                    "d": "+500 HU",
                                    "correct": "B",
                                    "explanation": "The Hounsfield scale is explicitly calibrated such that distilled water is 0 HU and air is -1000 HU."
                                }
                            }
                        ]
                    }
                ]
            }
        ]

        # =========================================================================
        # INSERT / SYNC COURSES, CHAPTERS & LESSONS
        # =========================================================================
        for cdata in courses_data:
            course = Course.query.filter_by(slug=cdata["slug"]).first()
            if not course:
                course = Course(
                    title=cdata["title"],
                    slug=cdata["slug"],
                    category=cdata["category"],
                    discipline=cdata["discipline"],
                    level=cdata["level"],
                    duration_hours=cdata["duration_hours"],
                    description=cdata["description"],
                    instructor_id=faculty_id,
                    is_published=True
                )
                db.session.add(course)
                db.session.commit()
                print(f"Created Course: {course.title}")
            else:
                # Update attributes if needed
                course.category = cdata["category"]
                course.discipline = cdata["discipline"]
                course.description = cdata["description"]
                db.session.commit()

            # Process Chapters
            for ch_idx, ch_data in enumerate(cdata.get("chapters", []), start=1):
                chapter = Chapter.query.filter_by(course_id=course.id, order_num=ch_idx).first()
                if not chapter:
                    chapter = Chapter(
                        course_id=course.id,
                        title=ch_data["title"],
                        order_num=ch_idx
                    )
                    db.session.add(chapter)
                    db.session.commit()

                # Process Lessons
                for l_idx, l_data in enumerate(ch_data.get("lessons", []), start=1):
                    lesson = Lesson.query.filter_by(chapter_id=chapter.id, order_num=l_idx).first()
                    video_embed = f"https://www.youtube.com/embed/{l_data['video_id']}?rel=0&enablejsapi=1"
                    if not lesson:
                        lesson = Lesson(
                            chapter_id=chapter.id,
                            title=l_data["title"],
                            duration_mins=l_data["duration_mins"],
                            video_url=video_embed,
                            content=l_data["content"],
                            order_num=l_idx
                        )
                        db.session.add(lesson)
                        db.session.commit()
                    else:
                        lesson.title = l_data["title"]
                        lesson.video_url = video_embed
                        lesson.content = l_data["content"]
                        db.session.commit()

                    # Primary Video entry in LessonVideo
                    primary_vid = LessonVideo.query.filter_by(lesson_id=lesson.id, video_id=l_data['video_id']).first()
                    if not primary_vid:
                        primary_vid = LessonVideo(
                            lesson_id=lesson.id,
                            video_id=l_data['video_id'],
                            title=l_data["title"],
                            channel_title="Academic Video Lecture",
                            thumbnail_url=f"https://img.youtube.com/vi/{l_data['video_id']}/mqdefault.jpg",
                            embed_url=video_embed,
                            language="en",
                            source="youtube",
                            is_primary=True,
                            order_num=1
                        )
                        db.session.add(primary_vid)

                    # Alternative Recommended Videos
                    for a_idx, alt in enumerate(l_data.get("alt_videos", []), start=2):
                        alt_vid = LessonVideo.query.filter_by(lesson_id=lesson.id, video_id=alt['video_id']).first()
                        if not alt_vid:
                            alt_vid = LessonVideo(
                                lesson_id=lesson.id,
                                video_id=alt['video_id'],
                                title=alt.get('title', 'Recommended Lecture'),
                                channel_title=alt.get('channel', 'Educational Channel'),
                                thumbnail_url=f"https://img.youtube.com/vi/{alt['video_id']}/mqdefault.jpg",
                                embed_url=f"https://www.youtube.com/embed/{alt['video_id']}?rel=0&enablejsapi=1",
                                language=alt.get('lang', 'en'),
                                source="youtube",
                                is_primary=False,
                                order_num=a_idx
                            )
                            db.session.add(alt_vid)

                    # Checkpoint Quiz
                    q_data = l_data.get("quiz")
                    if q_data:
                        quiz_entry = LessonQuiz.query.filter_by(lesson_id=lesson.id).first()
                        if not quiz_entry:
                            quiz_entry = LessonQuiz(
                                lesson_id=lesson.id,
                                question=q_data["question"],
                                option_a=q_data["a"],
                                option_b=q_data["b"],
                                option_c=q_data["c"],
                                option_d=q_data["d"],
                                correct_option=q_data["correct"],
                                explanation=q_data["explanation"],
                                order_num=1
                            )
                            db.session.add(quiz_entry)

                    db.session.commit()

        # =========================================================================
        # 2. STUDY MATERIALS (DIGITAL LIBRARY)
        # =========================================================================
        materials_data = [
            {
                "title": "Digital Image Processing (DIP) Mathematical Formulation & Algorithm Guide",
                "subject": "Digital Image Processing",
                "category": "notes",
                "description": "Complete academic revision formulas covering 2D Convolution, Discrete Fourier Transform (DFT), Sobel/Canny Edge derivations, and Histogram Equalization proofs.",
                "file_path": "dip_mathematical_handbook.pdf",
                "file_size_kb": 2450,
                "downloads_count": 310
            },
            {
                "title": "OpenCV 4 with Python & C++ Complete Reference & Filter Cheat Sheet",
                "subject": "Computer Vision",
                "category": "cheat-sheet",
                "description": "High-yield reference covering cv2.cvtColor, cv2.GaussianBlur, cv2.Canny, cv2.findContours, Haar cascades, and hardware-accelerated video capture.",
                "file_path": "opencv4_quick_reference.pdf",
                "file_size_kb": 1820,
                "downloads_count": 485
            },
            {
                "title": "Modern Computer Vision & YOLOv8 Object Detection Architecture Notes",
                "subject": "Computer Vision",
                "category": "notes",
                "description": "In-depth guide covering Single-Shot Detectors, C2f modules, PANet feature pyramids, Complete-IoU loss, and real-time GPU inference benchmarks.",
                "file_path": "yolov8_architecture_notes.pdf",
                "file_size_kb": 3120,
                "downloads_count": 420
            },
            {
                "title": "Digital Video Analytics & Compression: Optical Flow, H.264 & DeepSORT Blueprint",
                "subject": "Video Processing",
                "category": "notes",
                "description": "Complete guide on Group of Pictures (I/P/B frames), Chroma Subsampling (4:2:0), Gunnar Farneback Optical Flow, and DeepSORT Kalman tracking.",
                "file_path": "video_analytics_deepsort_blueprint.pdf",
                "file_size_kb": 2980,
                "downloads_count": 275
            }
        ]

        for mdata in materials_data:
            existing_mat = StudyMaterial.query.filter_by(title=mdata["title"]).first()
            if not existing_mat:
                mat = StudyMaterial(
                    title=mdata["title"],
                    subject=mdata["subject"],
                    category=mdata["category"],
                    description=mdata["description"],
                    file_path=mdata["file_path"],
                    file_size_kb=mdata["file_size_kb"],
                    uploaded_by=faculty_id,
                    downloads_count=mdata["downloads_count"]
                )
                db.session.add(mat)
                print(f"Added Study Material: {mdata['title']}")

        db.session.commit()

        # =========================================================================
        # 3. ONLINE EXAMS & QUESTIONS (DIP & COMPUTER VISION)
        # =========================================================================
        dip_course = Course.query.filter_by(slug="digital-image-processing-dip-mastery").first()
        cv_course = Course.query.filter_by(slug="computer-vision-opencv-pytorch-masterclass").first()

        # Exam 1: DIP Mid-Term
        exam1 = Exam.query.filter_by(title="Digital Image Processing (DIP) Comprehensive Mid-Term Assessment").first()
        if not exam1:
            exam1 = Exam(
                course_id=dip_course.id if dip_course else None,
                title="Digital Image Processing (DIP) Comprehensive Mid-Term Assessment",
                subject="Digital Image Processing",
                total_marks=20,
                passing_marks=10,
                duration_minutes=30,
                instructions="Answer all 10 multiple-choice questions. Time limit is 30 minutes. Automated scoring upon submission.",
                is_published=True,
                created_by=faculty_id
            )
            db.session.add(exam1)
            db.session.commit()

            q_list = [
                ("What does the amplitude of a 2D continuous image function f(x, y) represent?",
                 "Spatial coordinates", "Intensity / gray-level brightness", "Color frequency in Hertz", "Focal length", "B",
                 "In image representation f(x, y), x and y denote spatial coordinates, while the value f is the intensity or gray level at that coordinate."),
                ("For an 8-bit digital grayscale image, how many discrete intensity levels exist?",
                 "128", "256", "512", "1024", "B",
                 "For an 8-bit image, L = 2^8 = 256 discrete intensity levels (0 to 255)."),
                ("Which spatial filter is a non-linear filter that effectively eliminates salt-and-pepper noise?",
                 "Box averaging filter", "Median filter", "Sobel filter", "Laplacian filter", "B",
                 "Median filtering replaces the center pixel with the median of its neighbors, excelling at eliminating impulse noise without blurring edges."),
                ("In Histogram Equalization, what mathematical distribution function is used to transform the pixel intensities?",
                 "Cumulative Distribution Function (CDF)", "Gaussian Bell Curve", "Poisson Distribution", "Sine wave", "A",
                 "Histogram Equalization uses the Cumulative Distribution Function (CDF) as the intensity mapping transfer function."),
                ("What is the primary purpose of Non-Maximum Suppression (NMS) in the Canny edge detector?",
                 "To smooth image noise", "To thin wide edge responses into crisp 1-pixel wide contours", "To invert colors", "To compute DFT", "B",
                 "NMS suppresses pixels that are not local maxima along the gradient vector, reducing edge widths to exactly 1 pixel."),
                ("What happens when Morphological Erosion is applied to a binary image?",
                 "Foreground boundaries shrink and small noise specks disappear", "Holes inside foreground objects are filled", "Image size doubles", "Colors invert", "A",
                 "Erosion erodes boundary pixels of foreground objects, shrinking object areas and eliminating small isolated noise."),
                ("Which frequency component in the Fourier spectrum corresponds to edges and rapid intensity transitions?",
                 "Zero frequency (DC component)", "Low spatial frequencies", "High spatial frequencies", "Negative frequencies", "C",
                 "High spatial frequencies represent rapid spatial variations such as sharp edges, contours, and fine textural detail."),
                ("The Sobel operator calculates first derivatives using which type of mathematical operation?",
                 "2D Spatial Convolution with horizontal and vertical 3x3 kernels", "Fast Fourier Transform", "Run-Length Encoding", "Histogram stretch", "A",
                 "Sobel uses 3x3 spatial convolution kernels to calculate horizontal (Gx) and vertical (Gy) gradients."),
                ("Why is the HSV color model frequently chosen over RGB for color-based object tracking?",
                 "It has only one channel", "Hue represents color independently of illumination (Value)", "It is faster to load from disk", "It compresses images into JPEG", "B",
                 "In HSV, Hue encodes chromatic identity regardless of shadows or brightness shifts represented in the Value component."),
                ("What is the sequence of operations in Morphological Closing?",
                 "Dilation followed by Erosion", "Erosion followed by Dilation", "Filtering followed by FFT", "Inversion followed by Sobel", "A",
                 "Morphological Closing is defined as Dilation followed by Erosion, which bridges small gaps and closes interior holes.")
            ]

            for q_text, oa, ob, oc, od, ans, exp in q_list:
                q = Question(
                    exam_id=exam1.id,
                    question_text=q_text,
                    option_a=oa, option_b=ob, option_c=oc, option_d=od,
                    correct_option=ans,
                    explanation=exp,
                    marks=2
                )
                db.session.add(q)
            db.session.commit()
            print(f"Created Exam: {exam1.title} with 10 questions")

        # Exam 2: Computer Vision & Video Analytics Certification
        exam2 = Exam.query.filter_by(title="Computer Vision & Video Analytics Professional Certification Exam").first()
        if not exam2:
            exam2 = Exam(
                course_id=cv_course.id if cv_course else None,
                title="Computer Vision & Video Analytics Professional Certification Exam",
                subject="Computer Vision & Video Analytics",
                total_marks=20,
                passing_marks=12,
                duration_minutes=35,
                instructions="10 comprehensive questions covering deep learning vision, YOLOv8 object detection, optical flow, and video compression.",
                is_published=True,
                created_by=faculty_id
            )
            db.session.add(exam2)
            db.session.commit()

            cv_q_list = [
                ("What distinguishes single-stage detectors (like YOLO) from two-stage detectors (like Faster R-CNN)?",
                 "YOLO doesn't use neural networks", "YOLO predicts bounding boxes and classes in a single forward pass without a separate region proposal network", "Faster R-CNN is faster than YOLO", "YOLO only works on video", "B",
                 "YOLO is a single-stage detector performing bbox regression and classification simultaneously across the whole image in one pass."),
                ("In modern H.264 video compression, what does a 'B-frame' do?",
                 "Stores a raw uncompressed photo", "Predicts motion vectors bidirectionally using both past and future frames", "Contains only audio", "Marks end of stream", "B",
                 "B-frames (Bi-directional predictive) use temporal interpolation referencing both preceding and subsequent anchor frames."),
                ("What is the fundamental assumption behind the Lucas-Kanade Optical Flow method?",
                 "Brightness constancy and constant motion within a small local spatial neighborhood", "Camera must be completely stationary", "Objects never move faster than 1 pixel per hour", "Video must be in 4K", "A",
                 "Lucas-Kanade assumes pixel brightness remains constant over time and neighboring pixels share identical motion displacement."),
                ("In DeepSORT tracking, what mathematical algorithm is used to associate predicted tracks with incoming detections?",
                 "Dijkstra's Shortest Path", "Hungarian Algorithm (Munkres)", "Bubble Sort", "Binary Search", "B",
                 "The Hungarian algorithm solves the optimal bipartite matching problem between Kalman-predicted tracks and new object detections."),
                ("What is the primary role of Skip Connections in the U-Net biomedical segmentation architecture?",
                 "Bypass activations to prevent gradient explosion", "Concatenate high-resolution spatial features from encoder layers directly into decoder layers", "Delete background pixels", "Increase file size", "B",
                 "Skip connections carry fine localized spatial information from contracting encoder layers directly into expanding decoder layers."),
                ("In modern Latent Diffusion (Stable Diffusion), which component encodes raw images into compressed latent vectors?",
                 "CLIP text encoder", "Variational Autoencoder (VAE)", "ResNet-50", "YOLO Head", "B",
                 "A VAE encoder projects images into a 4x or 8x downsampled latent space where diffusion occurs efficiently."),
                ("In video surveillance, why is Gaussian Mixture Model (MOG2) preferred over simple frame subtraction?",
                 "It uses zero RAM", "It models multimodal pixel distributions to handle fluctuating backgrounds like waving trees or moving clouds", "It works without light", "It requires no CPU", "B",
                 "MOG2 maintains multiple Gaussians per pixel, adapting to repetitive dynamic background noise like foliage or rippling water."),
                ("In Computed Tomography (CT) scans, what tissue typically has an attenuation around +1000 Hounsfield Units (HU)?",
                 "Air", "Water", "Dense Bone", "Cerebrospinal fluid", "C",
                 "Dense cortical bone has an attenuation around +1000 HU, whereas air is -1000 HU and water is 0 HU."),
                ("What metric evaluates the overlap accuracy between a predicted bounding box and ground truth?",
                 "Intersection over Union (IoU)", "Mean Squared Error", "Cross Entropy", "Cosine Similarity", "A",
                 "Intersection over Union (IoU) measures the area of overlap divided by the area of union between predicted and ground truth boxes."),
                ("In feature matching, what does the RANSAC algorithm accomplish when computing a Homography matrix?",
                 "Calculates color histograms", "Filters out false outlier descriptor matches to compute a robust geometric transformation", "Compresses images", "Detects faces", "B",
                 "RANSAC (Random Sample Consensus) iteratively identifies inlier matches while disregarding false descriptor outlier mismatches.")
            ]

            for q_text, oa, ob, oc, od, ans, exp in cv_q_list:
                q = Question(
                    exam_id=exam2.id,
                    question_text=q_text,
                    option_a=oa, option_b=ob, option_c=oc, option_d=od,
                    correct_option=ans,
                    explanation=exp,
                    marks=2
                )
                db.session.add(q)
            db.session.commit()
            print(f"Created Exam: {exam2.title} with 10 questions")

        print("Image and Video Processing ecosystem successfully seeded into SmartEdu LMS! 🚀")

if __name__ == '__main__':
    seed_image_and_video_processing()
