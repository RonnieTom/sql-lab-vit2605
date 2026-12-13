import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
base = Path(__file__).resolve().parents[1]

for rel in ["IA/DB IA Hints.docx", "IA/DB Simple IA Revision.docx"]:
    p = base / rel
    z = zipfile.ZipFile(p)
    xml = z.read("word/document.xml")
    root_el = ET.fromstring(xml)
    texts = [t.text for t in root_el.iter(NS + "t") if t.text]
    print("===", rel, "===")
    print("".join(texts))
    print("\n")