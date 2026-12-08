
from pathlib import Path
from PIL import Image, ImageOps
import pytesseract
import shutil


def configure_tesseract():
    if shutil.which("tesseract") is None:
        windows_path = Path(
            r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        )

        if windows_path.exists():
            pytesseract.pytesseract.tesseract_cmd = str(windows_path)
        else:
            raise RuntimeError("Tesseract OCR is not installed")


def extract_text(image_path):
    configure_tesseract()

    with Image.open(image_path) as image:
        grayscale = ImageOps.grayscale(image)
        processed_image = ImageOps.autocontrast(grayscale)

        text = pytesseract.image_to_string(
            processed_image,
            lang="eng",
            config="--psm 6",
            timeout=30
        )

    return text


def save_raw_text(text, image_path, output_dir):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / f"{Path(image_path).stem}.txt"

    output_file.write_text(text, encoding="utf-8")

    return output_file


def process_images(input_dir, output_dir):
    input_dir = Path(input_dir)

    if not input_dir.is_dir():
        raise FileNotFoundError("Input directory not found")

    images = sorted(
        path for path in input_dir.iterdir()
        if path.is_file() and path.suffix.lower() == ".png"
    )

    results = []

    for image_path in images:
        result = {
            "source_filename": image_path.name,
            "status": "success",
            "raw_text": "",
            "raw_text_path": None,
            "error": None
        }

        try:
            text = extract_text(image_path)
            result["raw_text"] = text

            output_file = save_raw_text(
                text, image_path, output_dir
            )

            result["raw_text_path"] = str(output_file)

            if not text.strip():
                raise ValueError("No text extracted")

        except Exception as error:
            result["status"] = "failed"
            result["error"] = str(error)

        results.append(result)

    return results


if __name__ == "__main__":
    results = process_images("input", "output/raw_text")

    print("\n===== OCR PROCESSING REPORT =====\n")

    for result in results:
        print("File:", result["source_filename"])
        print("Status:", result["status"])

        if result["status"] == "success":
            print("Saved to:", result["raw_text_path"])
            print("Characters:", len(result["raw_text"]))
        else:
            print("Error:", result["error"])

        print("-" * 45)

    successful = sum(
        result["status"] == "success"
        for result in results
    )

    print("\nTotal Images:", len(results))
    print("Successful:", successful)
    print("Failed:", len(results) - successful)
