"""Files and canonical routes approved for the public static artifact."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANONICAL_ROUTES = {
    '/': 'index.html',
    '/about.html': 'about.html',
    '/contact.html': 'contact.html',
}
PUBLIC_FILES = (
    *CANONICAL_ROUTES.values(),
    'CNAME',
    'robots.txt',
    'sitemap.xml',
    'googlee070c71e8e027499.html',
    'styles/menu.css',
    'styles/style.css',
    'scripts/carousel.js',
    'scripts/cookies.js',
    'scripts/menu.js',
    'images/antibes-header.png',
    'images/baclony.jpg',
    'images/bathroom.jpg',
    'images/bathroom1.jpg',
    'images/bedroomgreen.jpg',
    'images/bedroomyellow.jpg',
    'images/bedroomyellow2.jpg',
    'images/favicon.png',
    'images/itineraries.jpg',
    'images/kitchen1.jpg',
    'images/living0.jpg',
    'images/living1.jpg',
    'images/living2.jpg',
    'images/living3.jpg',
    'images/wc.jpg',
)
