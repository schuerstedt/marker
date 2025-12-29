import subprocess
import time
import os

def test_qwen_cli(image_path, context=None):
    abs_path = os.path.abspath(image_path)
    if not os.path.exists(abs_path):
        print(f"Error: Image not found at {abs_path}")
        return

    # Use explicit ./ relative path from CWD as requested
    try:
        rel_path = os.path.relpath(abs_path, os.getcwd())
        if not rel_path.startswith('.'):
            rel_path = f"./{rel_path}"
    except ValueError:
        print(f"Error: Could not calculate relative path for {abs_path}")
        return

    if context:
        clean_context = context.replace("\n", " ").strip()
        prompt = f"Here is the context: {clean_context}. Now, describe the image {rel_path}"
    else:
        prompt = f"describe the image {rel_path}"
    
    cmd = ["qwen", "-p", prompt, "-y", "--model", "vision-model"]
    
    print(f"Running command: {' '.join(cmd)}")
    start_time = time.time()
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=120  # 2 minute timeout just in case
        )
        elapsed = time.time() - start_time
        
        print(f"\n--- Execution Time: {elapsed:.2f} seconds ---")
        if result.returncode == 0:
            print("\n--- Output ---")
            print(result.stdout)
        else:
            print("\n--- Error (Exit Code: {result.returncode}) ---")
            print(result.stderr)
            print(result.stdout)
            
    except subprocess.TimeoutExpired:
        print(f"\nError: Command timed out after {time.time() - start_time:.2f}s")
    except Exception as e:
        print(f"\nError executing command: {e}")

if __name__ == "__main__":
    # Path to the image we found
    img_path = "c2/An_Introduction_to_cognitive_behavior_therapy_skills_and_applications_-_Helen_kennerly/images/_page_16_Figure_1.jpeg"
    
    # Dummy context resembling the book text
    context = """
    not suggesting that these beliefs are necessarily unique to CBT – many of them may be shared by other approaches – but the combination of these principles goes some way towards characterising CBT.
    Figure 1.1 The basic cognitive principle
    This diagram shows how CBT works.
    """
    
    test_qwen_cli(img_path, context)
