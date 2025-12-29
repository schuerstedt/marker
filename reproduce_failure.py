import subprocess
import os

def test_prompt():
    # Path that failed
    rel_path = "./c3/The_Four_Greatest_Coaching_Conversations_-_Jerry_Connor/images/_page_40_Picture_3.jpeg"
    rel_chapter_path = "./c3/The_Four_Greatest_Coaching_Conversations_-_Jerry_Connor/chapters/007_the_be_conversation.md"
    
    # Verify file exists
    if not os.path.exists(rel_path):
        print(f"Error: Image {rel_path} does not exist!")
        return

    # The User's EXACT Prompt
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
    
    clean_prompt = complex_prompt_content.replace("\n", " ").strip()
    cmd = ["qwen", "-p", clean_prompt, "-y", "--model", "vision-model"] # Removed cleaning for local var but passed clean
    # Wait, the script cleans it. 
    
    print(f"Running reproduction with image: {rel_path}")
    print(f"Command length: {len(clean_prompt)} chars")
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        print("\n--- Output ---")
        print(result.stdout)
        print("\n--- Stderr ---")
        print(result.stderr)
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_prompt()
