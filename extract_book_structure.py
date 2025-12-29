import os
import argparse
import requests
import json
import re

def extract_structure(input_file, ollama_url, model):
    print(f"Reading {input_file} to extract structure...")
    
    with open(input_file, 'r', encoding='utf-8') as f:
        full_content = f.read(50000) # Read enough to find TOC
    
    # Attempt to find the Table of Contents
    toc_start = -1
    toc_headers = ["# contents", "# **contents**", "## contents", "# table of contents"]
    
    lower_content = full_content.lower()
    for header in toc_headers:
        idx = lower_content.find(header)
        if idx != -1:
            toc_start = idx
            break
            
    if toc_start != -1:
        print(f"Indices: Found TOC at char {toc_start}")
        # Take the next 5000 characters which should contain the TOC
        content_to_analyze = full_content[toc_start:toc_start+5000]
    else:
        print("Warning: Could not pinpoint TOC. Using first 10k chars.")
        content_to_analyze = full_content[:10000]

    prompt = f"""
You are a TOC Extractor. 
Below is the "Table of Contents" section from a markdown file.
It contains links like [Chapter Title](#page-x) or lines with Part numbers.

**Goal**: Extract the **Official Chapter Titles** and their **Link Targets**.

**Rules**:
1. Output a valid JSON array of objects.
2. Each object must have "title" and "link" fields.
3. "link" should be the anchor target (e.g., "#page-15-0"). If no link, use null.
4. "title" should be the cleaned chapter title.
5. Example Output:
[
  {{"title": "Chapter 1: The Start", "link": "#page-10-0"}},
  {{"title": "Chapter 2: Next Steps", "link": "#page-25-1"}}
]
6. Output ONLY the JSON. No clean-up text.

**TOC Text**:
{content_to_analyze}
"""

    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": "json" 
    }

    try:
        print(f"Querying {model}...")
        response = requests.post(f"{ollama_url}/api/generate", json=payload)
        response.raise_for_status()
        
        result_text = response.json()['response']
        print(f"Raw Output start: {result_text[:200].replace(chr(10), ' ')}...") 

        # Parse JSON
        try:
            chapters = json.loads(result_text)
            # Ensure chapters is a list
            if isinstance(chapters, dict):
                chapters = [chapters]
        except json.JSONDecodeError:
            # Fallback: try to find the list in the text
            json_match = re.search(r'\[.*\]', result_text, re.DOTALL)
            if json_match:
                chapters = json.loads(json_match.group(0))
            else:
                # Fallback: try to find a single object
                json_match = re.search(r'\{.*\}', result_text, re.DOTALL)
                if json_match:
                    chapters = [json.loads(json_match.group(0))]
                else:
                    raise ValueError("Could not parse JSON from LLM output")
        
        # Clean up titles if needed
        cleaned_chapters = []
        for ch in chapters:
            if isinstance(ch, dict) and "title" in ch:
                if ch["title"] and len(ch["title"]) > 3:
                    cleaned_chapters.append(ch)
            elif isinstance(ch, str): # Fallback for string list
                 cleaned_chapters.append({"title": ch, "link": None})
        
        output_file = input_file.replace(".md", "_structure.json")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(cleaned_chapters, f, indent=2)
            
        print(f"Structure extracted with {len(cleaned_chapters)} chapters.")
        print(f"Saved to {output_file}")
        return output_file
        
    except Exception as e:
        print(f"Error extracting structure: {e}")
        return None

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract book structure (TOC) using LLM.")
    parser.add_argument("input_file", help="Input markdown file")
    parser.add_argument("--url", default="http://localhost:11434", help="Ollama base URL")
    parser.add_argument("--model", default="qwen3:8b", help="Ollama model")
    
    args = parser.parse_args()
    
    extract_structure(args.input_file, args.url, args.model)
