marker_single /path/to/file.pdf --page_range "0,5-10,20" --output_dir test_output

# Activate the virtual environment first (if not already active)
source .venv/bin/activate

# Run the conversion
marker_single books/Coaching_for_Performance_fifth_edition_The_Principles_and_Practice_of_Coaching_and_Leadership_-_Sir_John_Whitmore.pdf \
  --use_llm \
  --llm_service marker.services.ollama.OllamaService \
  --ollama_base_url http://localhost:11434 \
  --ollama_model qwen3-vl:4b \
  --disable_image_extraction \
  --output_dir qwen_output_full


  llama3.2-vision

marker_single books/Coaching_for_Performance_fifth_edition_The_Principles_and_Practice_of_Coaching_and_Leadership_-_Sir_John_Whitmore.pdf \
  --use_llm \
  --llm_service marker.services.ollama.OllamaService \
  --ollama_base_url http://localhost:11434 \
  --ollama_model llama3.2-vision \
  --disable_image_extraction \
  --output_dir qwen_output_full



./run_optimized_conversion.sh books/Coaching...pdf final_book_run

