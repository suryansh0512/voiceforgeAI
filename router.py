import os
import csv

class ToolRouter:
    """Safe execution layer — all file ops restricted to the output/ folder."""

    def __init__(self, output_dir: str = "output"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

        self.allowed_extensions = {
            # Text & Data
            ".txt", ".csv", ".json", ".md", ".xml", ".yaml", ".yml", ".toml",
            # Python
            ".py",
            # Web
            ".html", ".htm", ".css", ".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte",
            # JVM
            ".java", ".kt", ".scala",
            # Systems
            ".c", ".h", ".cpp", ".hpp", ".cs", ".go", ".rs", ".swift",
            # Scripting
            ".rb", ".php", ".lua", ".sh", ".bat", ".ps1", ".r",
            # Database
            ".sql",
            # Config
            ".env", ".ini", ".cfg",
        }

    def _is_safe_filename(self, filename: str) -> bool:
        """Prevent directory traversal and restrict to allowed extensions."""
        ext = os.path.splitext(filename)[1].lower()
        if ext not in self.allowed_extensions:
            return False
        if ".." in filename or "/" in filename or "\\" in filename:
            return False
        return True

    def execute(self, action: str, parameters: dict) -> dict:
        """Route to the correct handler based on action string."""
        try:
            if action == "none":
                return {"status": "info", "message": "Chat response — no file action.", "file_path": None}
            elif action in ("create_text_file", "create_code_file"):
                return self._create_text_file(parameters)
            elif action == "create_csv_file":
                return self._create_csv_file(parameters)
            elif action == "summarize_text":
                return self._summarize(parameters)
            else:
                return {"status": "warning", "message": f"Unmapped intent: {action}. No action taken.", "file_path": None}
        except Exception as e:
            return {"status": "error", "message": f"Execution error: {e}", "file_path": None}

    def _create_text_file(self, params: dict) -> dict:
        filename = params.get("filename", "output.txt")
        content = params.get("content", "")

        if not self._is_safe_filename(filename):
            return {"status": "error", "message": f"Blocked: '{filename}' is not an allowed file type or contains unsafe path characters.", "file_path": None}

        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        return {"status": "success", "message": f"Created file: {filename}", "file_path": filepath}

    def _create_csv_file(self, params: dict) -> dict:
        filename = params.get("filename", "output.csv")
        headers = params.get("headers", [])
        rows = params.get("rows", [])

        if not self._is_safe_filename(filename):
            return {"status": "error", "message": f"Blocked: '{filename}' is not allowed.", "file_path": None}

        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if headers:
                writer.writerow(headers)
            writer.writerows(rows)
        return {"status": "success", "message": f"Created CSV: {filename}", "file_path": filepath}

    def _summarize(self, params: dict) -> dict:
        """Summarization is handled by the LLM — the chat_response IS the summary.
        If a filename is provided, also save it."""
        filename = params.get("filename")
        content = params.get("text", params.get("content", ""))

        if filename and self._is_safe_filename(filename):
            filepath = os.path.join(self.output_dir, filename)
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)
            return {"status": "success", "message": f"Summary saved to: {filename}", "file_path": filepath}

        return {"status": "info", "message": "Summary generated (see response above).", "file_path": None}
