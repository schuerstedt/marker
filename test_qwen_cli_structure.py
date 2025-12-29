import subprocess
import time
import re

def test_qwen_structure_cli():
    # Sample Cleaned TOC Text
    toc_text = """
    Contents
    Part I: Foundations
    Chapter 1: The Basics of CBT | #page-14-1
    Chapter 2: Assessment and Formulation | #page-45-0
    Part II: Applications
    Chapter 3: Anxiety Disorders | #page-89-0
    Conclusion | #page-200-1
    """
    
    prompt = f"""
You are a Book Structure Extractor.
Identify the **Chapter Titles** and their **Link Anchors** from the text below.

**Rules**:
1. Output ONE Chapter per line.
2. Format: "Chapter Title | #anchor"
3. Example: "Chapter 1: Beginnings | #page-14-0"
4. If no anchor is found, just output the title.
5. Ignore "Part One", "Introduction" if they don't have a link.
6. Do NOT output any intro text or markdown. Just the lines.

**Text**:
{toc_text}
"""

    # User requested using default qwen (omit --model) or qwen-code implicitly
    # CMD: qwen -p "..." -y
    
    # Sanitize prompt (newlines to spaces, though for structure extraction structure implies newlines. 
    # Let's see if CLI accepts newlines in -p? 
    # Usually shells break. I'll replace newlines with literal "\\n" OR just spaces.
    # But for a complex prompt like this, passing it as a single string with newlines might be tricky in subprocess
    # without shell=True which is unsafe.
    # Actually, the previous Vision prompt worked with newlines sanitised to spaces. 
    # But here the structure of the input text matters.
    # I will try to pass it as a single argument. subprocess handles the quoting.
    # But if the CLI tool itself splits by space internally, we are doomed.
    # Let's try passing the multiline string directly.
    
    cmd = ["qwen", "-p", prompt, "-y"] 
    
    print(f"Running Qwen CLI for structure extraction...")
    start_time = time.time()
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60
        )
        elapsed = time.time() - start_time
        print(f"\n--- Execution Time: {elapsed:.2f} seconds ---")
        
        if result.returncode == 0:
            print("\n--- Output ---")
            print(result.stdout)
            
            # Validation
            print("\n--- Parsing Check ---")
            found_lines = 0
            for line in result.stdout.split('\n'):
                if "|" in line:
                    print(f"Valid Line: {line.strip()}")
                    found_lines += 1
            print(f"Found {found_lines} valid chapter lines.")
        else:
            print(f"Error ({result.returncode}): {result.stderr}")
            
    except Exception as e:
        print(f"Execution failed: {e}")

if __name__ == "__main__":
    test_qwen_structure_cli()
