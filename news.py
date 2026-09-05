import requests
import xml.etree.ElementTree as ET

def get_headlines(limit: int = 5) -> str:
    try:
        resp = requests.get(
            "https://feeds.bbci.co.uk/news/rss.xml",
            timeout=5
        )
        if resp.status_code != 200:
            return ""
        root = ET.fromstring(resp.content)
        titles = [item.find("title").text for item in root.findall(".//item")[:limit]]
        return "\n".join(f"  - {t}" for t in titles)
    except Exception:
        return ""