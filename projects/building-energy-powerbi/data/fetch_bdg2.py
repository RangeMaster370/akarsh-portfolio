"""Download the three BDG2 files used here into data/raw (Git LFS media URLs, about 194 MB)."""
from pathlib import Path
from urllib.request import urlretrieve

BASE = "https://media.githubusercontent.com/media/buds-lab/building-data-genome-project-2/master/data/"
FILES = {"electricity.csv": "meters/raw/electricity.csv", "metadata.csv": "metadata/metadata.csv", "weather.csv": "weather/weather.csv"}

if __name__ == "__main__":
    out = Path(__file__).parent / "raw"
    out.mkdir(exist_ok=True)
    for name, path in FILES.items():
        print("downloading", name)
        urlretrieve(BASE + path, out / name)
