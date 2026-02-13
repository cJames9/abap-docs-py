import argparse
from scrapy.crawler import CrawlerProcess
from src.crawler import SapHelpSpider


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", required=True)
    parser.add_argument("--lang", default="en-US")

    args = parser.parse_args()

    process = CrawlerProcess()
    process.crawl(
        SapHelpSpider,
        version=args.version,
        lang=args.lang,
    )
    process.start()


if __name__ == "__main__":
    main()
