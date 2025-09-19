#!/usr/bin/env python3
"""
NZ Immigration Visa Pages Scraper
Downloads HTML content from all visa sublinks on immigration.govt.nz
"""

import requests
from bs4 import BeautifulSoup
import time
import os
from urllib.parse import urljoin, urlparse
import re
from pathlib import Path

class NZVisaScraper:
    def __init__(self, base_url="https://www.immigration.govt.nz/visas/", delay=1):
        self.base_url = base_url
        self.delay = delay  # Seconds between requests to be respectful
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.downloaded_urls = set()
        
    def sanitize_filename(self, url):
        """Create a safe filename from a URL"""
        # Get the path part of the URL
        path = urlparse(url).path
        # Remove leading/trailing slashes and replace remaining slashes with underscores
        filename = path.strip('/').replace('/', '_')
        # Remove or replace invalid characters
        filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
        # Ensure it ends with .html
        if not filename.endswith('.html'):
            filename += '.html'
        # Handle empty filenames
        if filename == '.html':
            filename = 'index.html'
        return filename
    
    def get_page_content(self, url):
        """Fetch content from a URL with error handling"""
        try:
            print(f"Fetching: {url}")
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            print(f"Error fetching {url}: {e}")
            return None
    
    def find_visa_links(self, content, base_url):
        """Extract visa-related links from page content"""
        soup = BeautifulSoup(content, 'html.parser')
        links = set()
        
        # Find all links
        for link in soup.find_all('a', href=True):
            href = link['href']
            full_url = urljoin(base_url, href)
            
            # Only include links that are part of the visa section
            if ('immigration.govt.nz' in full_url and 
                ('visa' in full_url.lower() or 'work' in full_url.lower() or 
                 'study' in full_url.lower() or 'visit' in full_url.lower())):
                # Avoid duplicate pages and non-content pages
                if not any(skip in full_url for skip in ['#', 'javascript:', 'mailto:', '.pdf', '.doc']):
                    links.add(full_url)
        
        return links
    
    def discover_all_links(self):
        """Discover all visa-related links from the main visa pages"""
        all_links = set()
        pages_to_check = [self.base_url]
        checked_pages = set()
        
        print("Discovering visa pages and sublinks...")
        
        while pages_to_check:
            current_url = pages_to_check.pop(0)
            if current_url in checked_pages:
                continue
                
            checked_pages.add(current_url)
            content = self.get_page_content(current_url)
            
            if content:
                new_links = self.find_visa_links(content, current_url)
                for link in new_links:
                    if link not in all_links and link not in checked_pages:
                        all_links.add(link)
                        # Add certain pages back to pages_to_check for deeper discovery
                        if any(pattern in link for pattern in ['/visas/', '/work/', '/study/', '/visit/']):
                            if len(pages_to_check) < 20:  # Limit to prevent infinite loops
                                pages_to_check.append(link)
            
            time.sleep(self.delay)
        
        print(f"Discovered {len(all_links)} unique visa-related URLs")
        return all_links
    
    def download_pages(self, urls, output_dir="nz_visa_pages"):
        """Download HTML content from all URLs"""
        # Create output directory
        Path(output_dir).mkdir(exist_ok=True)
        
        successful_downloads = 0
        failed_downloads = 0
        
        print(f"Starting download of {len(urls)} pages to '{output_dir}' directory...")
        
        for i, url in enumerate(urls, 1):
            if url in self.downloaded_urls:
                continue
                
            print(f"[{i}/{len(urls)}] Downloading: {url}")
            
            content = self.get_page_content(url)
            if content:
                filename = self.sanitize_filename(url)
                filepath = Path(output_dir) / filename
                
                # Handle duplicate filenames
                counter = 1
                original_filepath = filepath
                while filepath.exists():
                    name_part = original_filepath.stem
                    extension = original_filepath.suffix
                    filepath = original_filepath.parent / f"{name_part}_{counter}{extension}"
                    counter += 1
                
                try:
                    with open(filepath, 'w', encoding='utf-8') as f:
                        f.write(content)
                    print(f"  → Saved as: {filepath.name}")
                    self.downloaded_urls.add(url)
                    successful_downloads += 1
                except IOError as e:
                    print(f"  → Error saving {filepath}: {e}")
                    failed_downloads += 1
            else:
                failed_downloads += 1
            
            # Be respectful with delays
            time.sleep(self.delay)
        
        print(f"\nDownload complete!")
        print(f"Successfully downloaded: {successful_downloads} pages")
        print(f"Failed downloads: {failed_downloads} pages")
        print(f"Files saved in: {os.path.abspath(output_dir)}")
        
        return successful_downloads, failed_downloads

def main():
    print("NZ Immigration Visa Pages Scraper")
    print("=" * 40)
    
    # Initialize scraper
    scraper = NZVisaScraper(delay=2)  # 2 second delay to be respectful
    
    # Discover all visa-related links
    visa_urls = scraper.discover_all_links()
    
    if not visa_urls:
        print("No visa URLs found. Please check the website structure.")
        return
    
    # Show discovered URLs
    print(f"\nDiscovered URLs:")a