#!/bin/bash
set -e

# Usage: ./run_batch_conversion.sh <input_folder_with_pdfs>
# Example: ./run_batch_conversion.sh books

INPUT_DIR=$1

if [ -z "$INPUT_DIR" ]; then
    echo "Usage: $0 <input_folder>"
    exit 1
fi

if [ ! -d "$INPUT_DIR" ]; then
    echo "Error: Input directory $INPUT_DIR does not exist."
    exit 1
fi

# Ensure ./run_optimized_conversion.sh is executable
chmod +x ./run_optimized_conversion.sh

# Find all PDFs recursively
find "$INPUT_DIR" -type f -name "*.pdf" | while read -r pdf_file; do
    echo "----------------------------------------------------------------"
    echo "Found PDF: $pdf_file"
    
    # Get directory of the PDF
    pdf_dir=$(dirname "$pdf_file")
    
    # Get basename without extension
    pdf_basename=$(basename "$pdf_file" .pdf)
    
    # The output directory created by marker will be pdf_dir/pdf_basename
    book_output_dir="$pdf_dir/$pdf_basename"
    
    # Check if output directory exists and has content
    if [ -d "$book_output_dir" ]; then
        if [ -d "$book_output_dir/chapters" ] && [ "$(ls -A $book_output_dir/chapters)" ]; then
            echo "SKIPPING: Output already exists and appears complete at $book_output_dir"
            continue
        fi
        
        if [ -f "$book_output_dir/${pdf_basename}_with_descriptions.md" ]; then
             echo "SKIPPING: Enriched markdown exists at $book_output_dir"
             continue
        fi
    fi

    echo "PROCESSING: $pdf_file -> $book_output_dir"
    
    # Call the optimized conversion script with the directory containing the PDF as the output base
    ./run_optimized_conversion.sh "$pdf_file" "$pdf_dir" < /dev/null
    
    if [ $? -eq 0 ]; then
        echo "SUCCESS: Processed $pdf_file"
    else
        echo "FAILURE: Failed to process $pdf_file"
    fi
    
done
