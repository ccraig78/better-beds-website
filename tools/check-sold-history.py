#!/usr/bin/env python3
"""Verify discoverable sold listings never become available-stock claims."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote
import json
import re

ROOT=Path(__file__).resolve().parents[1]
items=json.loads((ROOT/'data/inventory.json').read_text())['items']
retained={i['url']:i for i in items if i['status']=='sold' and i['productType']=='Beds' and i.get('keepSoldListing')}

class Cards(HTMLParser):
    def __init__(self,source):
        super().__init__(); self.sold=[]; self.active=[]; self.current=None; self.feed(source)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='article':
            self.current=[]
            if 'data-sold-item' in a:
                assert 'data-inventory-item' not in a
                self.sold.append(self.current)
            elif 'data-inventory-item' in a:self.active.append(self.current)
        if tag=='a' and self.current is not None:self.current.append(a.get('href'))
    def handle_endtag(self,tag):
        if tag=='article':self.current=None

used=(ROOT/'used-beds.html').read_text()
cards=Cards(used)
assert {url for card in cards.sold for url in card}==set(retained)
assert len(cards.sold)==len(retained)
assert not set(retained).intersection(url for card in cards.active for url in card)
schemas=[json.loads(s) for s in re.findall(r'<script type="application/ld\+json">(.*?)</script>',used,re.S)]
collection=next(s for s in schemas if s['@type']=='CollectionPage')
assert not any(entry['url'].removeprefix('https://betterbeds.pro/') in retained for entry in collection['mainEntity']['itemListElement'])
catalog=(ROOT/'inventory.html').read_text()
assert not Cards(catalog).sold
assert not set(retained).intersection(url for card in Cards(catalog).active for url in card)
if retained:
    assert 'href="used-beds.html#sold-beds"' in catalog
    assert 'id="sold-beds"' in used and 'last listed asking prices' in used
for item in items:
    if item['status']!='sold':continue
    source=(ROOT/item['url']).read_text()
    assert 'class="sold-notice"' in source and 'This item has sold.' in source
    assert 'Last listed price' in source and 'https://schema.org/SoldOut' in source
    assert 'https://schema.org/InStock' not in source
    assert 'Text about this' not in source and 'Text about these' not in source
    assert quote(item['title']) not in source, item['id']+': purchase inquiry for a sold item'
    assert 'Browse current inventory' in source
    for photo in item.get('photos',[]):assert photo['src'] in source
answer=next(e['answer'] for e in json.loads((ROOT/'data/faq-knowledge.json').read_text())['entries'] if e['id']=='inventory')
for item in retained.values():
    assert item['title'] not in answer
    assert item['url'] not in (ROOT/'llms.txt').read_text()
print(f'PASS: {len(retained)} discoverable sold listings, separate stock counts/schema, original photos, sold notices and current-stock contact links.')
