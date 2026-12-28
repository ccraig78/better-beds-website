#!/usr/bin/env python3
"""Check the public product focus, used-bed catalog and retired page indexing."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.robotparser import RobotFileParser
import json
import re
from work_showcase import DESCRIPTION

ROOT=Path(__file__).resolve().parents[1]
retired={'older-beds.html','before-after.html','repair-example.html','truck-bed-repair.html','services.html'}
sitemap=(ROOT/'sitemap.xml').read_text()
robots=RobotFileParser()
robots.parse((ROOT/'robots.txt').read_text().splitlines())

class Links(HTMLParser):
    def __init__(self,source):
        super().__init__(); self.links=[]; self.sold_links=[]; self.in_sold=False; self.feed(source)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='article': self.in_sold='data-sold-item' in a
        if tag=='a':
            self.links.append(a.get('href'))
            if self.in_sold: self.sold_links.append(a.get('href'))
    def handle_endtag(self,tag):
        if tag=='article': self.in_sold=False

terms=r'\brepair(?:s|ed|ing)?\b|\b(?:re)?paint(?:s|ed|ing)?\b|\brefinish(?:ed|ing)?\b|\brestoration\b|\bbody[ -]?work\b|prepared older|older inventory'
def check_sales_copy(source,label):
    # Owner-supplied condition facts describe a listed item, not work for hire.
    # Keep service offers forbidden even when they use the same vocabulary.
    assert not re.search(r'(?:repair\w*|paint\w*|refinish\w*)[^.<>\n]{0,60}\bservices?\b|\bservices?\b[^.<>\n]{0,60}(?:repair\w*|paint\w*|refinish\w*)',source,re.I),label+': service offer'
    for fact in ('No previous repairs','Factory paint'):
        source=source.replace(fact,'')
    assert not re.search(terms,source,re.I),label+': obsolete service promotion'

for path in ROOT.glob('*.html'):
    source=path.read_text()
    if path.name=='gallery.html':
        assert DESCRIPTION in source
        assert '<meta name="robots" content="noindex, follow">' in source
        assert 'gallery.html' not in sitemap
        archive=json.loads((ROOT/'data/work-gallery.json').read_text())['photos']
        links=Links(source).links
        assert len(archive)==len(set(photo['src'] for photo in archive))==71
        assert all(links.count(photo['src'])==1 and (ROOT/photo['src']).is_file() for photo in archive)
        source=re.sub(r'(<img [^>]*?) alt="[^"]*"',r'\1',source.replace(DESCRIPTION,''))
    check_sales_copy(source,path.name)
    if path.name in retired:
        assert '<meta name="robots" content="noindex, follow">' in source,path.name
        assert 'http-equiv="refresh"' not in source,path.name+': crawlers must see noindex'
        assert path.name not in sitemap,path.name+': retired URL in sitemap'
        assert 'used-beds.html' in Links(source).links,path.name+': no useful destination'
        for agent in ['Googlebot','Bingbot','OAI-SearchBot']:
            assert robots.can_fetch(agent,'https://betterbeds.pro/'+path.name), 'Allow crawling of noindex pages'
    else:
        assert not retired.intersection(Links(source).links),path.name+': retired service link'

for name in ['data/faq-knowledge.json','.well-known/agent.json','llms.txt']:
    data=(ROOT/name).read_text()
    check_sales_copy(data,name)
    assert not any(url in data for url in retired),name+': obsolete service URL'

items=json.loads((ROOT/'data/inventory.json').read_text())['items']
expected={item['url'] for item in items if item['status']=='available' and item.get('productType','Beds')=='Beds' and item['condition'] in ['Gently used','Used condition','Refurbished']}
source=(ROOT/'used-beds.html').read_text()
page=Links(source)
sold_expected={item['url'] for item in items if item.get('status')=='sold' and item.get('productType','Beds')=='Beds' and item.get('keepSoldListing')}
assert set(page.sold_links)==sold_expected,(set(page.sold_links),sold_expected)
actual=(set(page.links)-set(page.sold_links)).intersection({item['url'] for item in items})
assert actual==expected,(actual,expected)
assert 'https://betterbeds.pro/used-beds.html' in sitemap
assert '<meta name="robots" content="index, follow, max-image-preview:large">' in source
assert 'used-beds.html' in Links((ROOT/'index.html').read_text()).links
for name in ['index.html','inventory.html','used-beds.html','contact.html']:
    assert 'gallery.html' in Links((ROOT/name).read_text()).links,name
profile=json.loads((ROOT/'.well-known/agent.json').read_text())
assert profile['used_beds_url']=='https://betterbeds.pro/used-beds.html'
assert any(service['name']=='Used truck bed sales' for service in profile['services'])
assert (ROOT/'_config.yml').read_text().count('exclude:')==1
assert 'stock_preparation' not in profile
assert not any(entry['id']=='stock-preparation' for entry in json.loads((ROOT/'data/faq-knowledge.json').read_text())['entries'])
config=(ROOT/'_config.yml').read_text()
assert '  - assets/images/gallery' not in config
assert '  - assets/images/before-after' in config
print(f'PASS: sales-only public content/metadata, {len(retired)} crawlable noindex retired URLs, historical gallery with 71 photos, and {len(expected)} correctly filtered used-bed listing(s).')
