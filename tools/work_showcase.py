"""Render the original Better Beds gallery as a record of past sales."""
from html import escape


DESCRIPTION = 'These are truck beds we repaired and painted before selling them to customers.'


def render_gallery(archive):
    photos = archive['photos']
    by_id = {photo['id']: photo for photo in photos}
    featured = [by_id[key] for key in archive['featured']]
    remaining = [photo for photo in photos if photo['id'] not in archive['featured']]

    def tile(photo):
        src = escape(photo['src'], quote=True)
        alt = escape(photo['alt'], quote=True)
        return f'''<figure class="work-tile">
<a href="{src}" data-work-photo target="_blank" rel="noopener">
<img src="{src}" alt="{alt}" width="{photo['width']}" height="{photo['height']}" loading="lazy" decoding="async">
</a>
</figure>'''

    return f'''<section class="work-section"><div class="wrap">
<h1>Previous work gallery</h1>
<p class="work-lead">{DESCRIPTION}</p>
<div class="work-grid">{''.join(tile(photo) for photo in featured)}</div>
<details class="work-archive">
<summary>Show {len(remaining)} more photos</summary>
<div class="work-grid">{''.join(tile(photo) for photo in remaining)}</div>
</details>
</div></section>
<dialog class="work-viewer" aria-labelledby="work-viewer-title" aria-describedby="work-viewer-caption">
<div class="work-viewer-header"><h2 id="work-viewer-title">Previous work</h2><button type="button" data-work-close autofocus>Close</button></div>
<figure><img data-work-full src="{escape(featured[0]['src'], quote=True)}" alt="" loading="lazy"><figcaption id="work-viewer-caption" aria-live="polite"></figcaption></figure>
<div class="work-viewer-controls"><button type="button" data-work-prev>Previous</button><a data-work-original target="_blank" rel="noopener">Open original</a><button type="button" data-work-next>Next</button></div>
</dialog>'''
