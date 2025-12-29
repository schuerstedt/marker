import os
import re
import argparse
import requests
import base64
import datetime
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from PIL import Image
import io

def encode_image(image_path):
    try:
        with Image.open(image_path) as img:
            img.thumbnail((1024, 1024))
            buffered = io.BytesIO()
            img.save(buffered, format="JPEG", quality=85)
            return base64.b64encode(buffered.getvalue()).decode('utf-8')
    except Exception as e:
        print(f"Error resizing: {e}")
        return None

def get_simple_description(image_path, ollama_url, model):
    start_time = time.time()
    try:
        base64_image = encode_image(image_path)
        if not base64_image: return None
        
        # SUPER SIMPLE PROMPT
        prompt = "Describe this image in detail."
        
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "images": [base64_image]
        }
        
        print(f"  -> Sending SIMPLE prompt for {os.path.basename(image_path)}...")
        response = requests.post(f"{ollama_url}/api/generate", json=payload, timeout=120)
        response.raise_for_status()
        result = response.json()['response'].strip()
        
        elapsed = time.time() - start_time
        print(f"  <- Finished in {elapsed:.2f} seconds.")
        return result
    except Exception as e:
        print(f"Error ({time.time() - start_time:.2f}s): {e}")
        return None

def process_image_simple(match, base_dir, ollama_url, model, images_subdir=None):
    image_rel_path = match.group(2)
    image_id = os.path.basename(image_rel_path)
    
    full_image_path = os.path.join(base_dir, image_rel_path)
    if images_subdir:
        subdir_path = os.path.join(base_dir, images_subdir, image_id)
        if os.path.exists(subdir_path):
            full_image_path = subdir_path
            
    if os.path.exists(full_image_path):
        return get_simple_description(full_image_path, ollama_url, model)
    return None

def run_test(input_file, ollama_url, model, images_dir):
    base_dir = os.path.dirname(input_file)
    with open(input_file, 'r') as f: content = f.read()
    
    matches = list(re.finditer(r'!\[(.*?)\]\((.*?)\)', content))
    print(f"Found {len(matches)} images. Testing the first 5...")
    
    for i, match in enumerate(matches[:5]): # Only test first 5
        print(f"\n--- Image {i+1} ---")
        process_image_simple(match, base_dir, ollama_url, model, images_dir)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input_file")
    parser.add_argument("--model", default="llama3.2-vision")
    parser.add_argument("--images_dir", default="images")
    args = parser.parse_args()
    
    run_test(args.input_file, "http://localhost:11434", args.model, args.images_dir)
