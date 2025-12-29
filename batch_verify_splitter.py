import os
import subprocess
import glob

def get_target_md_file(dir_path):
    # Try to find _with_descriptions.md first
    desc_files = glob.glob(os.path.join(dir_path, "*_with_descriptions.md"))
    if desc_files:
        return desc_files[0]
    
    # Fallback to any .md file that matches the directory name approx or is the main file
    # Exclude strict chapters or readme
    md_files = glob.glob(os.path.join(dir_path, "*.md"))
    if not md_files:
        return None
        
    # Pick the largest md file
    md_files.sort(key=lambda x: os.path.getsize(x), reverse=True)
    return md_files[0]

def verify_all():
    base_dir = "/home/mac/projects/marker/coaching"
    splitter_script = "/home/mac/projects/marker/smart_splitter.py"
    
    subdirs = [d for d in os.listdir(base_dir) if os.path.isdir(os.path.join(base_dir, d))]
    subdirs.sort()
    
    results = []
    
    for subdir in subdirs:
        if subdir == "The_Four_Greatest_Coaching_Conversations_-_Jerry_Connor":
            continue # Already verified
            
        full_dir_path = os.path.join(base_dir, subdir)
        target_md = get_target_md_file(full_dir_path)
        
        if not target_md:
            print(f"SKIPPING {subdir}: No markdown file found.")
            results.append((subdir, "SKIPPED", "No MD file"))
            continue
            
        print(f"PROCESSING {subdir} -> {os.path.basename(target_md)}")
        
        # Output dir for chapters
        output_dir = os.path.join(full_dir_path, "chapters_smart_split")
        
        # Run splitter
        cmd = ["python3", splitter_script, target_md, output_dir]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            stdout = result.stdout
            stderr = result.stderr
            
            if result.returncode == 0:
                # Check output for success message
                success_lines = [l for l in stdout.split('\n') if "Successfully extracted" in l]
                if success_lines:
                    count = success_lines[0].split()[2]
                    print(f"SUCCESS: {subdir} - Extracted {count} chapters")
                    results.append((subdir, "SUCCESS", f"{count} chapters"))
                else:
                    print(f"FAILED (Logic): {subdir} - {stdout}")
                    results.append((subdir, "FAILED", "No chapters extracted (Fallback Logic?)"))
            else:
                print(f"FAILED (Error): {subdir} - {stderr}")
                results.append((subdir, "ERROR", "Script crashed"))
                
        except Exception as e:
            print(f"ERROR executing {subdir}: {e}")
            results.append((subdir, "EXCEPTION", str(e)))

    print("\n" + "="*30)
    print("BATCH VERIFICATION SUMMARY")
    print("="*30)
    for name, status, details in results:
        print(f"{name:<50} | {status:<10} | {details}")

if __name__ == "__main__":
    verify_all()
