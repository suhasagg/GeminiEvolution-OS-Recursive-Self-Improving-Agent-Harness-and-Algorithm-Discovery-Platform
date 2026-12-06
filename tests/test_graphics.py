from pathlib import Path
import re,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
def test_readme_graphics():
    refs=re.findall(r"!\[[^\]]+\]\((docs/[^)]+\.svg)\)",(ROOT/"README.md").read_text())
    assert len(refs)>=24 and len(refs)==len(set(refs))
    for p in refs:
        r=ET.parse(ROOT/p).getroot()
        assert r.tag=="{http://www.w3.org/2000/svg}svg"
        assert r.get("viewBox") and r.get("width") and r.get("height")
        assert not r.findall(".//{http://www.w3.org/2000/svg}script")
        if "animations/" in p:assert r.findall(".//{http://www.w3.org/2000/svg}animate")
