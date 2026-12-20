"""Collect official tourism photo candidates for manual review; never auto-publish matches."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import urljoin

import httpx

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".photo-research"
DOMAINS = {
    "ahilyanagar": "ahilyanagar.maharashtra.gov.in", "akola": "akola.gov.in",
    "amravati": "amravati.gov.in", "beed": "beed.gov.in", "bhandara": "bhandara.gov.in",
    "buldhana": "buldhana.nic.in", "chandrapur": "chanda.nic.in",
    "chhatrapati-sambhajinagar": "chhatrapatisambhajinagar.maharashtra.gov.in",
    "dharashiv": "dharashiv.maharashtra.gov.in", "dhule": "dhule.gov.in",
    "gadchiroli": "gadchiroli.gov.in", "gondia": "gondia.gov.in", "hingoli": "hingoli.nic.in",
    "jalgaon": "jalgaon.gov.in", "jalna": "jalna.gov.in", "kolhapur": "kolhapur.gov.in",
    "latur": "latur.gov.in", "mumbai-city": "mumbaicity.gov.in",
    "mumbai-suburban": "mumbaisuburban.gov.in", "nagpur": "nagpur.gov.in",
    "nanded": "nanded.gov.in", "nandurbar": "nandurbar.gov.in", "nashik": "nashik.gov.in",
    "palghar": "palghar.gov.in", "parbhani": "parbhani.gov.in", "pune": "pune.gov.in",
    "raigad": "raigad.gov.in", "ratnagiri": "ratnagiri.gov.in", "sangli": "sangli.nic.in",
    "satara": "satara.gov.in", "sindhudurg": "sindhudurg.nic.in", "solapur": "solapur.gov.in",
    "thane": "thane.nic.in", "wardha": "wardha.gov.in", "washim": "washim.gov.in",
    "yavatmal": "yavatmal.gov.in",
}


class TourismParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = {}
        self.images = []
        self.anchor = None
        self.text = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta" and a.get("property") == "og:image" and a.get("content", "").startswith("https://"):
            self.images.append({"url": a["content"], "alt": "Page lead photograph"})
        if tag == "a":
            self.anchor = a.get("href", "")
            if "/tourist-place/" in self.anchor:
                self.links.setdefault(self.anchor, {"title": a.get("title", ""), "image": None})
        if tag == "img" and a.get("src", "").startswith("https://"):
            image = {"url": a["src"], "alt": a.get("alt", "")}
            self.images.append(image)
            if self.anchor in self.links:
                self.links[self.anchor]["image"] = image

    def handle_endtag(self, tag):
        if tag == "a":
            self.anchor = None

    def handle_data(self, value):
        self.text.append(value)


def inspect(url):
    with httpx.Client(follow_redirects=True, timeout=30, headers={"User-Agent": "Bhatkanti/1.0 (tourism photo reference research)"}) as client:
        response = client.get(url)
        response.raise_for_status()
        parser = TourismParser()
        parser.feed(response.text)
        return {"source": str(response.url), "links": parser.links, "images": parser.images,
                "text": " ".join(" ".join(parser.text).split())}


def district_item(item):
    district, domain = item
    path = CACHE / f"{district}.json"
    if path.exists():
        return district, json.loads(path.read_text(encoding="utf-8"))
    try:
        result = inspect(f"https://{domain}/en/tourist-places/")
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        return district, result
    except Exception as exc:
        return district, {"error": str(exc)}


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--url")
    args.add_argument("--policies", action="store_true")
    args.add_argument("--pages", type=Path)
    args.add_argument("--refresh", action="store_true")
    options = args.parse_args()
    CACHE.mkdir(exist_ok=True)
    if options.pages:
        pages = json.loads(options.pages.read_text(encoding="utf-8"))
        def collect_page(item):
            slug, url = item
            path = CACHE / f"page-{slug}.json"
            try:
                result = json.loads(path.read_text(encoding="utf-8")) if path.exists() and not options.refresh else inspect(url)
                path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
                return slug, result
            except Exception as exc:
                return slug, {"error": str(exc)}
        with ThreadPoolExecutor(max_workers=4) as pool:
            for slug, result in pool.map(collect_page, pages.items()):
                print(slug, json.dumps(result.get("images", result.get("error")), ensure_ascii=True), flush=True)
    elif options.policies:
        def policy(item):
            district, domain = item
            try:
                result = inspect(f"https://{domain}/en/website-policies/")
                (CACHE / f"policy-{district}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
                text = result["text"]
                index = text.lower().find("copyright policy")
                return district, text[index:index + 1400]
            except Exception as exc:
                return district, str(exc)
        with ThreadPoolExecutor(max_workers=4) as pool:
            for district, content in pool.map(policy, DOMAINS.items()):
                print(district, content, flush=True)
    elif options.url:
        print(json.dumps(inspect(options.url), ensure_ascii=True, indent=2))
    else:
        with ThreadPoolExecutor(max_workers=4) as pool:
            for district, result in pool.map(district_item, DOMAINS.items()):
                print(district, result.get("error", ""), flush=True)
                for url, data in result.get("links", {}).items():
                    if data.get("image"):
                        print(" ", data["title"], url, flush=True)
