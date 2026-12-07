from urllib.parse import  urlparse,parse_qs
def get_video_id(url):
    parsed=urlparse(url)
    if "youtube.com" in parsed.netloc:
        if parsed.path=="/watch":
            return parse_qs(parsed.query).get("v",[None])[0]
        if parsed.path.startswith("/embed/"):
            return parsed.path.split("/")[2]
        if parsed.path.startswith("/shorts/"):
            return parsed.path.split("/")[2]










