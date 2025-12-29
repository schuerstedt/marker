# GetBookContentFromPDF

A high-performance pipeline to convert PDF books into structured, AI-enriched Markdown with context-aware image descriptions.

## Overview

This tool solves the problem of converting PDFs into LLM-ready text by:
1.  **Converting** PDF to Markdown using [Marker](https://github.com/VikParuchuri/marker).
2.  **Splitting** the book into logical chapters immediately to isolate context.
3.  **Describing** every image using a Vision LLM (Qwen-VL) running locally via Ollama/CLI.
    -   The LLM reads the *specific chapter file* where the image appears to understand the context.
    -   It outputs a structured description (Observation, Structure, Interpretation).

## Architecture: "Split-First"

1.  **Input**: A folder of PDFs (e.g., `books/`).
2.  **Step 1: Conversion**: `marker_single` converts PDF -> Markdown + Images.
3.  **Step 2: Splitting**: `smart_splitter.py` splits the giant Markdown file into `chapters/`.
    -   *Crucial*: It automatically rewrites image links from `images/foo.jpg` to `../images/foo.jpg` so they work inside the chapter subfolder.
4.  **Step 3: Enrichment**: `inject_image_descriptions.py` iterates through `chapters/*.md`.
    -   It calls the `qwen` CLI, passing the **chapter markdown file** as the context source.
    -   It updates the markdown with the AI-generated description.

## Prerequisites

-   **Linux/macOS** (Bash required)
-   **Python 3.12+**
-   **Ollama** running locally.
-   **Qwen CLI**: You must have the `qwen` command line tool installed and configured to point to your model (aliased as `--model vision-model` in the scripts, or configure your CLI defaults).

## Installation

1.  Clone this repository:
    ```bash
    git clone https://github.com/edunmore/getbookcontentfrompdf.git
    cd getbookcontentfrompdf
    ```

2.  Install Python dependencies:
    ```bash
    pip install -r requirements.txt
    ```

## Usage

### Batch Processing (Recommended)
To process an entire directory of PDFs (e.g., `my_books/`):

```bash
./run_batch_conversion.sh my_books
```

-   This will create a subfolder for each book in `my_books/`.
-   Each book folder will contain:
    -   `images/`: Extracted images.
    -   `chapters/`: The final, split, and AI-described markdown files.
    -   `original.md`: The raw marker output.

### Single File Processing
To process a single PDF:

```bash
./run_optimized_conversion.sh path/to/book.pdf output_directory
```

## Logs

The system produces detailed logs for debugging:
-   **Batch Log**: `marker_batch_<foldername>.log` (General progress)
-   **LLM Debug Log**: `debug_llm_YYYYMMDD_HHMMSS.log` (Exact prompts sent to Qwen and its raw responses).

## Troubleshooting

-   **LLM Refusals ("I cannot see...")**: The prompt has been reinforced to shout "YOU CAN SEE THIS IMAGE". If it persists, ensure your `qwen` CLI is correctly loading the vision model.
-   **Path Issues**: Ensure you run the scripts from the root of the repository so relative paths work correctly.
