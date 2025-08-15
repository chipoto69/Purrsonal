from pathlib import Path
import json
from slugify import slugify

def write_artifacts(page, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    jdir = out_dir / "json"
    mdir = out_dir / "md"
    jdir.mkdir(parents=True, exist_ok=True)
    mdir.mkdir(parents=True, exist_ok=True)
    sha = page.sha256
    (jdir / f"{sha}.json").write_text(page.model_dump_json(indent=2), encoding="utf-8")
    title = (page.text or "").splitlines()[0][:80] if (page.text or "") else page.url
    slug = slugify(title) or "page"
    front = f"---\ntitle: "{title}"\nsource: {page.url}\nfetched_at: {page.fetched_at.isoformat()}\nsha256: {sha}\n---\n\n"
    (mdir / f"{slug}-{sha[:8]}.md").write_text(front + (page.md or ""), encoding="utf-8")
