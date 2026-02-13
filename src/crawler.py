import re
import scrapy
from pathlib import Path
from urllib.parse import urljoin


class SapHelpSpider(scrapy.Spider):
    name = "sap_help"

    custom_settings = {
        "ROBOTSTXT_OBEY": False,
        "DOWNLOAD_DELAY": 0.3,
        "LOG_LEVEL": "INFO",
    }

    def __init__(self, version="7.54", lang="en-US", *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.version = version
        self.lang = lang
        self.version_flat = version.replace(".", "")

        self.base_url = (
            f"https://help.sap.com/doc/abapdocu_{self.version_flat}_index_htm/"
            f"{self.version}/{self.lang}/"
        )

        self.start_urls = [urljoin(self.base_url, "abap_docu_tree.htm")]

        self.output_dir = Path(f"sapdocs/{self.version}/{self.lang}")
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.files_to_download = set()
        self.assets_downloaded = set()

    # ----------------------------------
    # PARSE TREE
    # ----------------------------------
    def parse(self, response):
        self.logger.info("Parsing tree...")

        links = response.xpath("//a[starts-with(@href,'javascript:call_link')]")

        for link in links:
            href = link.attrib.get("href")
            match = re.search(r"'([^']+\.htm[l]?)'", href)
            if match:
                filename = match.group(1)
                self.files_to_download.add(filename)

        self.logger.info(f"Encontrados {len(self.files_to_download)} arquivos.")

        for filename in self.files_to_download:
            yield response.follow(filename, self.parse_page)

    # ----------------------------------
    # PARSE PAGE
    # ----------------------------------
    def parse_page(self, response):
        self.save_file(response)

        # 🔥 Baixar CSS
        css_links = response.css("link[rel='stylesheet']::attr(href)").getall()

        for css in css_links:
            full_url = urljoin(response.url, css)

            if full_url not in self.assets_downloaded:
                self.assets_downloaded.add(full_url)
                yield response.follow(full_url, self.save_file)

        # (Opcional) Baixar imagens
        img_links = response.css("img::attr(src)").getall()

        for img in img_links:
            full_url = urljoin(response.url, img)

            if full_url not in self.assets_downloaded:
                self.assets_downloaded.add(full_url)
                yield response.follow(full_url, self.save_file)

    # ----------------------------------
    # SAVE FILE GENERIC
    # ----------------------------------
    def save_file(self, response):
        relative_path = response.url.replace(self.base_url, "")
        file_path = self.output_dir / relative_path

        file_path.parent.mkdir(parents=True, exist_ok=True)

        with open(file_path, "wb") as f:
            f.write(response.body)

        self.logger.info(f"Saved: {file_path}")
