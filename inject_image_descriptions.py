import os
import re
import argparse

import base64
from concurrent.futures import ThreadPoolExecutor, as_completed

from PIL import Image
import io

def encode_image(image_path):
    # Resize image for performance (max 1024px)
    try:
        with Image.open(image_path) as img:
            img.thumbnail((1024, 1024))
            buffered = io.BytesIO()
            img.save(buffered, format="JPEG", quality=85)
            return base64.b64encode(buffered.getvalue()).decode('utf-8')
    except Exception as e:
        print(f"Error resizing image {image_path}: {e}")
        # Fallback to raw check
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')

import datetime

# Create a unique log file for this run
START_TIME = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
LOG_FILE = f"debug_llm_{START_TIME}.log"

def log_debug(image_id, prompt, response):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    separator = "=" * 80
    
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"\n{separator}\n")
        f.write(f"TIMESTAMP: {timestamp}\n")
        f.write(f"IMAGE ID:  {image_id}\n")
        f.write(f"{separator}\n")
        f.write(f"--- PROMPT SENT ---\n")
        f.write(prompt)
        f.write(f"\n\n--- RESPONSE RECEIVED ---\n")
        f.write(response if response else "[NO RESPONSE/ERROR]")
        f.write(f"\n{separator}\n")

import subprocess

def get_image_description(image_path, ollama_url, model, chapter_file_path, image_id):
    # Prepare Relative Path for CLI
    try:
        abs_path = os.path.abspath(image_path)
        rel_path = os.path.relpath(abs_path, os.getcwd())
        if not rel_path.startswith('.'):
            rel_path = f"./{rel_path}"
    except ValueError:
        print(f"Error calculating relative path for {image_path}")
        return None

    # Helper to clean response
    def clean_response(text):
        # Look for the start of the structured output
        # Support "Type:", "**Type:**", etc.
        match = re.search(r'(?i)(\*\*|__)?Type(\*\*|__)?:\s*', text)
        if match:
            return text[match.start():].strip()
        return text.strip()

    # Helper to run CLI command
    def run_cli_prompt(prompt_text):
        # Sanitize newlines for CLI argument safety
        clean_prompt = prompt_text.replace("\n", " ").strip()
#        cmd = ["qwen", "-p", clean_prompt, "-y", "--model", "vision-model"]
        cmd = ["gemini", "-p", clean_prompt, "-y"]
        
        try:
            print(f"  -> Sending CLI prompt for {image_id}...")
            print(f"     {cmd}")
            # Run from CWD, pointing to relative image path
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120) 
            
            if result.returncode == 0:
                return clean_response(result.stdout)
            else:
                print(f"  !! CLI Error: {result.stderr}")
                return None
        except subprocess.TimeoutExpired:
            print(f"  !! CLI Timeout (120s)")
            return None
        except Exception as e:
            print(f"  !! Execution Error: {e}")
            return None

    # Calculate relative path for the chapter file (context)
    try:
        abs_chapter_path = os.path.abspath(chapter_file_path)
        rel_chapter_path = os.path.relpath(abs_chapter_path, os.getcwd())
        if not rel_chapter_path.startswith('.'):
            rel_chapter_path = f"./{rel_chapter_path}"
    except ValueError:
        rel_chapter_path = chapter_file_path # Fallback

    # --- 1. Complex Prompt ---
    complex_prompt_content = f"""
You are an expert technical editor.

You are given:
(A) Image file: {rel_path}
(B) Chapter text file: {rel_chapter_path}

NON-NEGOTIABLE ORDER:
1) Read and analyze the IMAGE FIRST. Do not open or use the chapter text until you finish the Visual Proof step.
2) Only after Visual Proof is complete, use the chapter text to help with interpretation.

VISUAL PROOF (must be completed, otherwise stop):
Provide 6-10 "Visual Proof Points" that can only come from the image itself, not from the chapter text.
Each proof point must be a concrete, low-level detail such as:
- exact words/labels seen in the image (if any), or
- number of arrows/boxes/axes, or
- relative positions (left/right/top/bottom), or
- clothing/gesture/objects/background features, or
- chart axis labels/units, legend items, tick marks (if readable).
If you cannot provide at least 6 proof points, output ONLY: "ERROR: Image not read" and nothing else.

Then classify the image: PHOTO / CHART / CONCEPT_DIAGRAM / TABLE / UI_SCREENSHOT / MIXED.

Then write the description with strict separation of sources:
- Observation (image-only): describe what is visible.
- Structure (image-only): explain organization (for charts/diagrams/tables; else "N/A").
- Text (image-only): transcribe any visible text exactly (or "None").
- Interpretation (context-informed): explain intended meaning using the chapter text, but do not add any new visual claims.

SOURCE DISCIPLINE:
Anything you got from the chapter file must be marked as (context).
Anything you saw must be marked as (image).
Do NOT guess the source (film/TV/book) or identify people.

Output format:
Proof: 1) ... 2) ... 3) ... (each ends with (image))
Type: ...
Observation: ...
Structure: ...
Text: ...
Interpretation: ...
"""

    response = run_cli_prompt(complex_prompt_content)
    
    if response and len(response) > 50:
        log_debug(image_id, complex_prompt_content, response)
        return response
    
    # --- 2. Fallback Simple Prompt ---
    print(f"  !! Complex prompt failed/empty. Retrying with SIMPLE prompt...")
    # Even in fallback, we point to the file but emphasize the image
    simple_prompt = f"IMAGE: {rel_path}. CONTEXT FILE: {rel_chapter_path}. Task: Describe the image visually using the file for content."
    
    response = run_cli_prompt(simple_prompt)
    if response:
        log_debug(image_id, simple_prompt, response)
        return f"[Refined Description via Fallback]\n{response}"
        
    return None

import time

def process_image_match(match, base_dir, ollama_url, model, images_subdir=None, context_text=""):
    alt_text = match.group(1)
    image_rel_path = match.group(2)
    image_id = os.path.basename(image_rel_path)
    
    # If images were moved to a subdir (e.g. "images"), we need to look there.
    full_image_path = os.path.join(base_dir, image_rel_path)
    final_rel_path = image_rel_path
    
    if images_subdir:
        subdir_image_path = os.path.join(base_dir, images_subdir, image_id)
        if os.path.exists(subdir_image_path):
            full_image_path = subdir_image_path
            final_rel_path = f"{images_subdir}/{image_id}"
    
    if os.path.exists(full_image_path) and (image_rel_path.lower().endswith('.png') or image_rel_path.lower().endswith('.jpg') or image_rel_path.lower().endswith('.jpeg')):
        print(f"Processing image: {image_id}")
        description = get_image_description(full_image_path, ollama_url, model, context_text, image_id)
        
        # Throttling to prevent system overload
        time.sleep(10)
        
        if description:
            # Replace the match with the new format and potentially updated path
            new_markdown = f"![{alt_text}]({final_rel_path})\n\n> **AI Description:** {description}\n"
            return (match.group(0), new_markdown)
    
    return (match.group(0), match.group(0)) # No change



def inject_descriptions(input_file, ollama_url, model, images_dir=None, image_filter=None):
    base_dir = os.path.dirname(input_file)
    
    with open(input_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Find all images: ![alt](path)
    image_matches = list(re.finditer(r'!\[(.*?)\]\((.*?)\)', content))
    
    # Filter matches if a filter is provided
    if image_filter:
        print(f"Filtering matching images containing: '{image_filter}'")
        image_matches = [m for m in image_matches if image_filter in m.group(2)]
    
    replacements = {}
    
    print(f"Found {len(image_matches)} images. Starting batch processing...")
    
    with ThreadPoolExecutor(max_workers=1) as executor: 
        futures = {}
        for match in image_matches:
            # We now pass the chapter filename itself as context
            chapter_filename = input_file
            
            futures[executor.submit(process_image_match, match, base_dir, ollama_url, model, images_dir, chapter_filename)] = match
        
        for future in as_completed(futures):
            original, replacement = future.result()
            if replacement != original:
                replacements[original] = replacement

    new_content = content
    for original, replacement in replacements.items():
        new_content = new_content.replace(original, replacement)
        
    output_file = input_file.replace(".md", "_with_descriptions.md")
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(new_content)
    
    print(f"Done. Saved to {output_file}")

import glob

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inject AI image descriptions into Marker markdown output.")
    parser.add_argument("input_path", help="Input markdown file OR directory containing markdown files")
    parser.add_argument("--url", default="http://localhost:11434", help="Ollama base URL")
    parser.add_argument("--model", default="qwen3-vl:4b", help="Ollama vision model")
    parser.add_argument("--images_dir", default=None, help="Subdirectory where images are located (optional)")
    parser.add_argument("--image_filter", default=None, help="Process only images matching this string")
    
    args = parser.parse_args()
    
    if os.path.isdir(args.input_path):
        # Process all .md files in directory
        print(f"Processing directory: {args.input_path}")
        md_files = sorted(glob.glob(os.path.join(args.input_path, "*.md")))
        if not md_files:
            print("No markdown files found in directory.")
        
        for md_file in md_files:
            print(f"\n=== Processing Chapter: {os.path.basename(md_file)} ===")
            inject_descriptions(md_file, args.url, args.model, args.images_dir, args.image_filter)
            
    else:
        # Single file
        inject_descriptions(args.input_path, args.url, args.model, args.images_dir, args.image_filter)
