import os, json, urllib.request, urllib.parse, time, ssl

OWNER = "datapizza-labs"
REPO = "datapizza-ai"
BRANCH = "main"  # se serve, cambia in "master"
TARGET_DIR = "datapizza-docs-md"
START_PATH = "docs"

API = f"https://api.github.com/repos/{OWNER}/{REPO}/contents/"

def make_request(url, max_retries=3, timeout=30):
    """Fa una richiesta HTTP con retry e timeout"""
    for attempt in range(max_retries):
        try:
            # Crea un context SSL che ignora certificati non verificati (se necessario)
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE

            req = urllib.request.Request(url)
            req.add_header('User-Agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')

            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as response:
                return response.read()
        except (urllib.error.URLError, TimeoutError) as e:
            print(f"Tentativo {attempt + 1} fallito per {url}: {e}")
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)  # Backoff esponenziale
            else:
                raise

def dl_file(url, out_path):
    """Scarica un file con retry"""
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    print(f"Scaricando: {out_path}")
    try:
        data = make_request(url)
        with open(out_path, "wb") as f:
            f.write(data)
    except Exception as e:
        print(f"Errore scaricando {url}: {e}")

def crawl(path, dest):
    """Crawl ricorsivo con gestione errori"""
    url = API + urllib.parse.quote(path) + f"?ref={BRANCH}"
    print(f"Esplorando: {path}")

    try:
        data = make_request(url)
        items = json.loads(data.decode('utf-8'))

        for it in items:
            if it["type"] == "file":
                file_path = os.path.join(dest, it["path"].split("/", 1)[1])
                dl_file(it["download_url"], file_path)
            elif it["type"] == "dir":
                crawl(it["path"], dest)
    except Exception as e:
        print(f"Errore esplorando {path}: {e}")

if __name__ == "__main__":
    crawl(START_PATH, TARGET_DIR)
    print(f"Scaricato in: {os.path.abspath(TARGET_DIR)}")
