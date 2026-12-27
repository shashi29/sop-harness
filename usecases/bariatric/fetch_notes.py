"""Save the sample notes listed in cases.json to data/mtsamples (git-ignored).

Notes are from https://www.mtsamples.com, which allows printing, sharing and
linking for educational purposes with credit. Do not commit them.
"""

import html
import json
import re
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE.parents[1] / "data" / "mtsamples"


def clinical_text(page):
    body = re.sub(r"(?is)<(script|style).*?</\1>", "", page)
    body = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>|</h\d>", "\n", body)
    text = html.unescape(re.sub(r"<[^>]+>", "", body)).replace("\xa0", " ")
    # Drop the site's summary line and header, then its closing boilerplate.
    start = re.search(r"practicing clinical documentation formats in [^\n]*?\.", text)
    if not start:
        raise ValueError("page layout not recognised")
    text = text[start.end():]
    for marker in ("About This Sample:", "Keywords:", "NOTE : These transcribed"):
        text = text.split(marker)[0]
    return re.sub(r"\n\s*\n+", "\n", text).strip() + "\n"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for case in json.loads((HERE / "cases.json").read_text(encoding="utf-8")):
        request = urllib.request.Request(case["url"], headers={"User-Agent": "research-script"})
        page = urllib.request.urlopen(request, timeout=30).read().decode("cp1252", "replace")
        (OUT / f"{case['id']}.txt").write_text(clinical_text(page), encoding="utf-8")
        print(case["id"], case["title"])
        time.sleep(1.5)


if __name__ == "__main__":
    main()
