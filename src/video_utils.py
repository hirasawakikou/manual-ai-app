import cv2
import os
import re

def extract_timestamp(text_line):
    """
    Extracts timestamp like '[TIMESTAMP: 01:23]' or '(01:23)' from a line.
    Returns seconds (int) or None.
    """
    # Match patterns like [TIMESTAMP: 01:23], (01:23), [01:23]
    patterns = [
        r"\[TIMESTAMP:\s*(\d{1,2}):(\d{2})\]",
        r"\((\d{1,2}):(\d{2})\)",
        r"\[(\d{1,2}):(\d{2})\]"
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text_line)
        if match:
            minutes = int(match.group(1))
            seconds = int(match.group(2))
            return minutes * 60 + seconds
    return None

def calculate_sharpness(frame):
    """
    Calculate image sharpness using Laplacian variance.
    Higher value = sharper image.
    """
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    return laplacian_var

def extract_best_frame_around_time(video_path, seconds, output_path, search_range_sec=1.0, num_candidates=10):
    """
    Extracts the best (sharpest) frame from around the specified time.
    Searches within +/- search_range_sec and evaluates num_candidates frames.
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return False
    
    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    
    # Calculate search range in frames
    center_frame = int(seconds * fps)
    start_frame = max(0, int((seconds - search_range_sec) * fps))
    end_frame = min(total_frames - 1, int((seconds + search_range_sec) * fps))
    
    # Calculate step size to get num_candidates frames
    frame_range = end_frame - start_frame
    if frame_range <= 0:
        step = 1
    else:
        step = max(1, frame_range // num_candidates)
    
    best_frame = None
    best_sharpness = -1
    
    # Evaluate frames in the range
    for frame_no in range(start_frame, end_frame + 1, step):
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_no)
        ret, frame = cap.read()
        
        if not ret:
            continue
        
        # Calculate sharpness
        sharpness = calculate_sharpness(frame)
        
        # Keep the sharpest frame
        if sharpness > best_sharpness:
            best_sharpness = sharpness
            best_frame = frame.copy()
    
    cap.release()
    
    # Save the best frame
    if best_frame is not None:
        cv2.imwrite(output_path, best_frame)
        return True
    
    return False

def extract_frame_at_time(video_path, seconds, output_path):
    """
    Extracts the best quality frame from around the specified time.
    Uses sharpness detection to avoid blurry frames.
    """
    # Use the improved function with default parameters
    return extract_best_frame_around_time(video_path, seconds, output_path)

def process_manual_and_extract_images(manual_text, video_path, output_dir="images"):
    """
    Parses the manual text, finds timestamps, extracts images,
    and returns Updated Text (with image links) and list of image paths.
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    updated_lines = []
    generated_images = []
    
    lines = manual_text.split('\n')
    for i, line in enumerate(lines):
        seconds = extract_timestamp(line)
        if seconds is not None:
            # Generate image filename
            image_name = f"step_{i}_{seconds}.jpg"
            image_path = os.path.join(output_dir, image_name)
            
            # Extract
            success = extract_frame_at_time(video_path, seconds, image_path)
            
            # Remove the timestamp tag from the line for cleaner text
            # (Optional: keep it if user wants to see time)
            # line = re.sub(r"\[TIMESTAMP:.*?\]", "", line).strip()
            
            updated_lines.append(line)
            
            if success:
                # Add Markdown Image tag below the line
                # Use relative path for Markdown validity
                rel_path = f"images/{image_name}"
                updated_lines.append(f"\n![作業イメージ]({rel_path})\n")
                generated_images.append(image_path)
        else:
            updated_lines.append(line)
            
    return '\n'.join(updated_lines), generated_images
