"""Discover the latest complete monthly release from the official ANP page."""
from html.parser import HTMLParser
import re
from urllib.parse import urljoin, urlsplit, unquote

import requests

CATALOG_URL = 'https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/serie-historica-de-precos-de-combustiveis'
GROUPS = ('gasolina-etanol', 'diesel-gnv', 'glp')


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            href = dict(attrs).get('href')
            if href:
                self.urls.append(urljoin(CATALOG_URL, href))


def discover_monthly_sources(html=None):
    """Only select published links; never guess file names or mix months."""
    if html is None:
        response = requests.get(CATALOG_URL, timeout=(10, 60))
        response.raise_for_status()
        html = response.text
    parser = Links()
    parser.feed(html)
    releases = {}
    for url in parser.urls:
        parsed = urlsplit(url)
        if parsed.scheme != 'https' or parsed.hostname != 'www.gov.br':
            continue
        path = unquote(parsed.path).lower()
        match = re.search(r'/anp/.*/shpc/dsan/(\d{4})/(\d{2})-', path)
        if not match or not path.endswith('.csv'):
            continue
        year, month = map(int, match.groups())
        if not 1 <= month <= 12:
            continue
        for group in GROUPS:
            if group in path:
                releases.setdefault((year, month), {})[group] = url
    complete = [period for period, groups in releases.items() if set(groups) == set(GROUPS)]
    if not complete:
        raise ValueError('A página da ANP não contém um mês completo com os três grupos CSV.')
    period = max(complete)
    return [releases[period][group] for group in GROUPS]
