#!/bin/bash
set -e

# Usage: ./run_optimized_conversion.sh <pdf_path> <output_dir> [optional marker_single flags...]

PDF_PATH=$1
OUTPUT_DIR=$2
shift 2
EXTRA_FLAGS="$@"

if [ -z "$PDF_PATH" ] || [ -z "$OUTPUT_DIR" ]; then
    echo "Usage: $0 <pdf_path> <output_dir> [optional marker_single flags...]"
    exit 1
fi

# Ensure virtualenv is active
if [[ -z "$VIRTUAL_ENV" ]]; then
    if [ -d ".venv" ]; then
        echo "Activating .venv..."
        source .venv/bin/activate
    else
        echo "Error: .venv not found or not active."
        exit 1
    fi
fi

echo "=== Step 1: Fast Marker Conversion (No LLM) ==="
# We force --extract_images so we have local files for step 2
marker_single "$PDF_PATH" \
    --output_dir "$OUTPUT_DIR" \
    --extract_images=True \
    $EXTRA_FLAGS

# Determine the base output filename (Marker creates a subdir based on pdf name)
PDF_BASENAME=$(basename "$PDF_PATH" .pdf)
MARKER_OUT_DIR="$OUTPUT_DIR/$PDF_BASENAME"
MARKDOWN_FILE="$MARKER_OUT_DIR/$PDF_BASENAME.md"

if [ ! -f "$MARKDOWN_FILE" ]; then
    echo "Error: Expected output file $MARKDOWN_FILE not found."
    exit 1
fi

echo -e "\n=== Step 1.5: Moving images to images/ subfolder ==="
IMAGES_DIR="$MARKER_OUT_DIR/images"
mkdir -p "$IMAGES_DIR"
# Move images if they exist
set +e
mv "$MARKER_OUT_DIR"/*.jpg "$MARKER_OUT_DIR"/*.jpeg "$MARKER_OUT_DIR"/*.png "$IMAGES_DIR/" 2>/dev/null
set -e

echo -e "\n=== Step 2: Smart Splitting Chapters ("$MARKDOWN_FILE") ==="
CHAPTERS_DIR="$MARKER_OUT_DIR/chapters"
# Note: smart_splitter.py now handles image path fixing (../images/)
python3 smart_splitter.py "$MARKDOWN_FILE" "$CHAPTERS_DIR"

if [ $? -ne 0 ]; then
    echo "Error splitting chapters."
    exit 1
fi

echo "Chapters created in: $CHAPTERS_DIR"

echo -e "\n=== Step 3: Injecting Image Descriptions (CLI, Per Chapter) ==="
# Pass the chapters directory to the injection script
# It will process each .md file in that directory
python3 inject_image_descriptions.py "$CHAPTERS_DIR" --model "vision-model" --images_dir "../images" 

if [ $? -ne 0 ]; then
    echo "Error running image description injection."
    exit 1
fi

echo "=== DONE ==="
echo "Full Output: $CHAPTERS_DIR (check *_with_descriptions.md files)"
echo "SUCCESS: Processed $PDF_PATH"
