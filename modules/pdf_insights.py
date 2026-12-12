import re
from io import BytesIO

from pypdf import PdfReader
from pypdf.errors import PdfReadError


def _number(pattern, text):
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        return None
    return int(match.group(1).replace(",", ""))


def analyze_placement_pdf(contents):
    try:
        reader = PdfReader(BytesIO(contents))
    except (PdfReadError, OSError) as error:
        raise ValueError("The uploaded file could not be read as a valid PDF.") from error

    if reader.is_encrypted:
        raise ValueError("Password-protected PDFs are not supported.")

    text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    if not text:
        raise ValueError(
            "No selectable text was found. Scanned or image-only PDFs are not supported."
        )

    normalized = re.sub(r"\s+", " ", text)
    metrics = {}
    patterns = {
        "Student records": r"(\d[\d,]*)\s+student records",
        "Records with recognized status": (
            r"recognized placement outcome is available for\s+(\d[\d,]*)\s+records"
        ),
        "Placed": r"of these,\s+(\d[\d,]*)\s+are recorded as placed",
        "Not placed": r"and\s+(\d[\d,]*)\s+as not placed",
        "Unrecognized or missing status": (
            r"(\d[\d,]*)\s+records have an unrecognized or missing placement status"
        ),
    }
    for label, pattern in patterns.items():
        value = _number(pattern, normalized)
        if value is not None:
            metrics[label] = value

    rate = re.search(
        r"overall placement rate\s+of\s+([\d.]+)\s*%",
        normalized,
        re.IGNORECASE,
    ) or re.search(
        r"placement rate\s*[:\-]?\s*([\d.]+)\s*%",
        normalized,
        re.IGNORECASE,
    )
    if rate:
        metrics["Placement rate"] = float(rate.group(1))

    for label in ("Average salary", "Median salary"):
        match = re.search(
            rf"{label}\s+([\d,]+(?:\.\d+)?)",
            normalized,
            re.IGNORECASE,
        )
        if match:
            metrics[label] = float(match.group(1).replace(",", ""))

    if "Placement rate" not in metrics and metrics.get("Placed") is not None:
        denominator = metrics.get("Records with recognized status")
        if denominator:
            metrics["Placement rate"] = metrics["Placed"] / denominator * 100

    return {"pages": len(reader.pages), "text": text, "metrics": metrics}
