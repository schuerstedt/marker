import os
import re
import argparse
import json

import shutil
import datetime

def log_debug(image_id, prompt, response, log_file="debug_llm.log"):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    separator = "=" * 80
    
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(f"\n{separator}\n")
        f.write(f"TIMESTAMP: {timestamp}\n")
        f.write(f"ID:        {image_id}\n")
        f.write(f"{separator}\n")
        f.write(f"--- PROMPT SENT ---\n")
        f.write(prompt)
        f.write(f"\n\n--- RESPONSE RECEIVED ---\n")
        f.write(response if response else "[NO RESPONSE/ERROR]")
        f.write(f"\n{separator}\n")

def is_toc_header(text):
    clean = text.lower().strip('# *')
    return clean in ["contents", "table of contents", "index"]

def get_toc_candidate_chunk(input_file):
    """
    Reads the file in chunks to find the Table of Contents.
    Returns the text chunk containing the TOC.
    """
    chunk_size = 10000
    with open(input_file, 'r', encoding='utf-8') as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            
            # Robust check for TOC header using regex
            # Matches: # Contents, # <span...>Contents, # **Contents**, etc.
            # We allow for optional HTML tags (<...>) and markdown formatting between # and the title
            match = re.search(r'^#+\s*(?:<[^>]+>\s*)*(\*\*|__)?(table of contents|contents|index)(\*\*|__)?', chunk, re.IGNORECASE | re.MULTILINE)
            if match:
                # Found it!
                print(f"DEBUG: Found TOC match: {match.group(0)}")
                # Slice from the match start to avoid previous noise (like praise pages)
                start_idx = match.start()
                clean_start_chunk = chunk[start_idx:]
                
                # Grab this slice plus the next full chunk to ensure we get the whole TOC
                next_chunk = f.read(chunk_size)
                return clean_start_chunk + next_chunk
    return None

def clean_toc_for_llm(text):
    # 1. Convert links [Title](target) -> "Title (target)"
    text = re.sub(r'\[(.*?)\]\((.*?)\)', r'\1 (\2)', text)
    # 2. Remove Bold/Italic ** or * or __
    text = re.sub(r'\*\*|__|\*', '', text)
    # 3. Remove Header hashes
    text = re.sub(r'^#+\s+', '', text, flags=re.MULTILINE)
    # 4. Remove HTML spans if possible, but they might be important? 
    # Actually the TOC usually uses standard links. The bodies use spans.
    # We only need the Link target from the TOC.
    return text

def extract_chapters_via_llm(toc_text, ollama_url, model):
    cleaned_text = clean_toc_for_llm(toc_text)
    print("Asking LLM to extract chapters from Cleaned TOC chunk...")
    # print(f"DEBUG: Cleaned Chunk Start: {cleaned_text[:200]}...") # reduce noise
    
    prompt = f"""
You are a Book Structure Extractor.
Identify the **Chapter Titles** and their **Link Anchors** from the text below.

**Rules**:
1. Output ONE Chapter per line.
2. Format: "Chapter Title | #anchor"
3. Example: "Chapter 1: Beginnings | #page-14-0"
4. If no anchor is found, just output the title.
5. Ignore "Praise", "Copyright", etc. Keep only the main content structure.
6. Do NOT output any intro text or markdown. Just the lines.

**Text**:
{cleaned_text[:6000]}
"""

    import subprocess
    
    # Use generic qwen command without specific model to use default (likely cleaner/faster for text)
    # or use what user passed? User said: "omit --model parameter it will use the normal qwen version"
    # But the function signature has 'model'.
    # If model is 'qwen3:8b' (default) or whatever, the user might prefer we ignore it and use the CLI default?
    # User said: "if you omit the --model parameter it will use the normal qwen version - give it a try"
    # So I will IGNORE the 'model' argument for the CLI call here, effectively using the "Smart Default".
    
    cmd = ["qwen", "-p", prompt, "-y"]
    
    try:
        print("Running Qwen CLI for structure extraction...")
        # Run subprocess
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        
        if result.returncode != 0:
            print(f"CLI Error: {result.stderr}")
            log_debug("STRUCTURE_EXTRACTION", prompt, f"ERROR: {result.stderr}")
            return []
            
        content = result.stdout.strip()
        print(f"DEBUG: LLM Raw Output (first 100 chars): {content[:100]}...")
        log_debug("STRUCTURE_EXTRACTION", prompt, content)
        
        # Parse Line-by-Line
        chapters = []
        for line in content.split('\n'):
            line = line.strip()
            if "|" in line:
                parts = line.split("|")
                title = parts[0].strip()
                link = parts[1].strip()
                chapters.append({"title": title, "link": link})
        return chapters
    except Exception as e:
        print(f"LLM/CLI Error: {e}")
        return []

def clean_filename(text):
    text = re.sub(r'[^\w\s-]', '', text).strip().lower()
    return re.sub(r'[-\s]+', '_', text)

def fix_image_paths(text):
    """
    Rewrites image paths to be relative to the chapters directory (one level deep).
    Converts 'images/foo.jpg' -> '../images/foo.jpg'
    """
    def repl(m):
        alt = m.group(1)
        path = m.group(2)
        # If it looks like a local image path not already traversing up
        if not path.startswith('http') and not path.startswith('/') and not path.startswith('..'):
            if path.startswith('./'):
                path = path[2:]
            return f"![{alt}](../{path})"
        return m.group(0)

    return re.sub(r'!\[(.*?)\]\((.*?)\)', repl, text)

def split_by_anchors(input_file, output_dir, chapters):
    """
    Splits the file using the extracted anchor links as cut points.
    Anchor format: #page-X-Y
    In the markdown, these appear as <span id="page-X-Y"></span> or within links [Text](#page-X-Y)
    """
    if os.path.exists(output_dir):
        shutil.rmtree(output_dir)
    os.makedirs(output_dir)
    
    with open(input_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # Create a map of index -> chapter info
    # We need to find where each anchor occurs in the text
    
    chapter_indices = []
    
    # Always include preamble
    chapter_indices.append({"index": 0, "title": "Preamble"})
    
    print(f"Locating {len(chapters)} split points...")
    
    for chap in chapters:
        link = chap.get("link")
        title = chap.get("title", "Chapter")
        
        if not link:
            continue
            
        # The link in TOC is like "#page-14-0"
        # In the body it might be <span id="page-14-0"> or just id="page-14-0"
        # We search for the ID part "page-14-0"
        
        # Remove #
        target_id = link.lstrip('#')
        
        # Search for this ID in the content
        # Common Marker patterns:
        # <span id="page-14-0"></span>
        # [1](#page-14-0) (Reference links, careful!)
        # We want the Definition of the ID, which is usually the span.
        
        # Find the span
        # We look for 'id="target_id"'
        pattern = f'id="{re.escape(target_id)}"'
        match = re.search(pattern, content)
        
        if match:
            # Use the start of the line or nearby
            idx = match.start()
            # Simple heuristic: Split AT the span instance.
            chapter_indices.append({"index": idx, "title": title})
        else:
            print(f"Warning: Anchor {target_id} not found in body.")

    # Sort indices
    chapter_indices.sort(key=lambda x: x["index"])
    
    # Split
    for i in range(len(chapter_indices)):
        start_info = chapter_indices[i]
        start_idx = start_info["index"]
        
        if i < len(chapter_indices) - 1:
            end_idx = chapter_indices[i+1]["index"]
            chunk = content[start_idx:end_idx]
        else:
            chunk = content[start_idx:]
            
        # Fix image paths for subdirectory placement
        chunk = fix_image_paths(chunk)

        filename = f"{i:03d}_{clean_filename(start_info['title'])}.md"
        with open(os.path.join(output_dir, filename), 'w', encoding='utf-8') as out:
            out.write(chunk)
        print(f"Created {filename} ({len(chunk)} chars)")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input_file")
    parser.add_argument("output_dir")
    parser.add_argument("--url", default="http://localhost:11434")
    parser.add_argument("--model", default="qwen3:8b")
    args = parser.parse_args()
    
    # 1. Try to find TOC
    toc_chunk = get_toc_candidate_chunk(args.input_file)
    
    if toc_chunk:
        print("Table of Contents candidate found.")
        chapters = extract_chapters_via_llm(toc_chunk, args.url, args.model)
        
        if chapters and len(chapters) > 2:
            print(f"Successfully extracted {len(chapters)} chapters. Splitting by anchors.")
            split_by_anchors(args.input_file, args.output_dir, chapters)
            return
        else:
            print("LLM failed to extract meaningful structure from TOC chunk.")
    else:
        print("No Table of Contents found.")
    
    # 2. Fallback: Sequential Chunk Splitting (Not implemented fully yet, placeholder)
    print("Fallback strategy: Sequential Logical Splitting would go here.")

if __name__ == "__main__":
    main()
