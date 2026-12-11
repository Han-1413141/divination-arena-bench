"""Verify a local copy of the publisher-hosted catalogue. This tool never downloads it."""
import hashlib
import json
from pathlib import Path
import sys


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify(path):
    import fitz
    here = Path(__file__).resolve().parent
    source = json.loads((here/"sources.json").read_text(encoding="utf8"))["sources"][0]
    cards = json.loads((here/"cards.json").read_text(encoding="utf8"))["cards"]
    if digest(path.read_bytes()) != source["sha256"]:
        raise ValueError("Different PDF edition")
    seen = {}
    with fitz.open(path) as doc:
        indexed_pages = {}
        for entry in source["plate_rows"]:
            page_number = entry["pdf_page"]
            if page_number not in indexed_pages:
                indexed_pages[page_number] = doc[page_number - 1].get_image_info(xrefs=True)
            appearances = [item for item in indexed_pages[page_number] if item["xref"] == entry["xref"]]
            if not any([round(v,1) for v in item["bbox"]]==entry["bounds_pt"] for item in appearances):
                raise ValueError("Plate placement differs")
            if digest(doc.xref_stream_raw(entry["xref"])) != entry["pdf_stream_sha256"]:
                raise ValueError("Plate stream differs")
            for column, card_id in enumerate(entry["card_ids"],start=1):
                if card_id in seen: raise ValueError("Duplicate card")
                seen[card_id]={"pdf_page":entry["pdf_page"],"row":entry["row"],"column":column}
    if seen != {x["id"]:x["original_plate"] for x in cards} or len(seen)!=52:
        raise ValueError("Card locations differ")
    return {"pdf_sha256":source["sha256"],"plate_rows":len(source["plate_rows"]),"card_slots":len(seen)}


if __name__=="__main__":
    if len(sys.argv)!=2: raise SystemExit("Usage: verify_reference.py LOCAL_PDF")
    print(json.dumps(verify(Path(sys.argv[1]))))
