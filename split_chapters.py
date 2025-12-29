import os
import re
import argparse
import json
import shutil

def clean_text_for_match(text):
    # Remove markdown links [text](link) -> text
    text = re.sub(r'\[(.*?)\]\(.*?\)', r'\1', text)
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    # Remove markdown headers hash and bold
    text = re.sub(r'[*#]', '', text).strip()
    # Remove non-alphanumeric key chars for comparison
    return "".join(c for c in text.lower() if c.isalnum())

def is_list_item(line):
    # Checks if a line looks like a markdown list item (TOC entry)
    # - [Title]... or 1. [Title]...
    return re.match(r'^\s*[-*+]\s+', line) or re.match(r'^\s*\d+\.\s+', line)

def split_markdown_by_chapters(input_file, output_dir, structure_file=None):
    """
    Splits a markdown file into chapters.
    If structure_file is provided, scans the file for lines matching the structure titles.
    Otherwise, defaults to splitting by H1 headers.
    """
    if os.path.exists(output_dir):
        shutil.rmtree(output_dir)
    os.makedirs(output_dir)

    with open(input_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # Load structure if available
    valid_titles = []
    if structure_file and os.path.exists(structure_file):
        try:
            with open(structure_file, 'r', encoding='utf-8') as f:
                valid_titles = json.load(f)
            print(f"Loaded {len(valid_titles)} valid chapters from structure.")
        except Exception as e:
            print(f"Error loading structure file: {e}")

    split_indices = []
    chapter_titles = []

    if valid_titles:
        # Structure-Guided Split Strategy
        print("Using structure-guided splitting...")
        lines = content.split('\n')
        
        # Always start with Preamble
        split_indices.append(0)
        chapter_titles.append("Preamble")
        
        current_line_idx = 0
        
        for title in valid_titles:
            clean_title = clean_text_for_match(title)
            if not clean_title: continue
            
            found_idx = -1
            
            # Search forward from current position
            for i in range(current_line_idx, len(lines)):
                line = lines[i]
                
                # Filter 1: Ignore list items (TOC)
                if is_list_item(line): continue
                
                clean_line = clean_text_for_match(line)
                
                # Check for containment
                if clean_title in clean_line:
                    # Filter 2: Length heuristic (Title shouldn't be a small part of a massive sentence)
                    # Allow some buffer for "Chapter X: " prefix or formatting
                    if len(clean_line) < len(clean_title) * 3:
                        found_idx = i
                        break
            
            if found_idx != -1:
                print(f"Match found for '{title}' at line {found_idx + 1}")
                split_indices.append(found_idx)
                chapter_titles.append(title)
                current_line_idx = found_idx + 1
            else:
                print(f"Warning: Could not locate start of chapter '{title}'")
        
        # Add end of file index
        split_indices.append(len(lines))
        
        # Write files
        for i in range(len(split_indices) - 1):
            start = split_indices[i]
            end = split_indices[i+1]
            
            # If two splits are the same (e.g. missing chapter), skip
            if start == end: continue
            
            chunk_content = "\n".join(lines[start:end]).strip()
            
            # Use structure title for filename, or "Preamble"
            if i == 0:
                filename = "00_Preamble.md"
            else:
                title_text = chapter_titles[i]
                safe_title = re.sub(r'[^a-zA-Z0-9]+', '_', title_text).strip('_')
                if len(safe_title) > 50: safe_title = safe_title[:50].strip('_')
                filename = f"{i:03d}_{safe_title}.md"
            
            if chunk_content:
                # Fix relative image links
                chunk_content = chunk_content.replace("](images/", "](../images/")
                with open(os.path.join(output_dir, filename), 'w', encoding='utf-8') as f:
                    f.write(chunk_content)
                print(f"Created: {filename}")

    else:
        # Fallback: Regex H1 Split Strategy
        print("No structure file provided. Using H1 regex splitting...")
        parts = re.split(r'(^# .+)', content, flags=re.MULTILINE)
        
        current_content = parts[0]
        current_filename = "00_Preamble.md"
        chapter_count = 1
        
        # Check preamble
        if current_content.strip():
             current_content = current_content.replace("](images/", "](../images/")
             with open(os.path.join(output_dir, current_filename), 'w', encoding='utf-8') as f:
                 f.write(current_content.strip())
             print(f"Created: {current_filename}")
        
        for i in range(1, len(parts), 2):
            header = parts[i].strip()
            body = parts[i+1] if i+1 < len(parts) else ""
            
            full_content = header + "\n" + body
            full_content = full_content.replace("](images/", "](../images/")
            
            # Generate filename
            title_text = header.lstrip('# ').strip()
            title_text = re.sub(r'<[^>]+>', '', title_text)
            title_text = re.sub(r'\[(.*?)\]\(.*?\)', r'\1', title_text)
            safe_title = re.sub(r'[^a-zA-Z0-9]+', '_', title_text).strip('_')
            if len(safe_title) > 50: safe_title = safe_title[:50].strip('_')
            
            filename = f"{chapter_count:03d}_{safe_title}.md"
            
            with open(os.path.join(output_dir, filename), 'w', encoding='utf-8') as f:
                f.write(full_content.strip())
            print(f"Created: {filename}")
            chapter_count += 1

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Split Marker markdown output by chapter.")
    parser.add_argument("input_file", help="Input markdown file")
    parser.add_argument("output_dir", help="Output directory for chapters")
    parser.add_argument("--structure", help="Optional JSON file with list of chapter titles", default=None)
    parser.add_argument("--debug", action="store_true", help="Enable debug output")
    args = parser.parse_args()

    split_markdown_by_chapters(args.input_file, args.output_dir, args.structure)
