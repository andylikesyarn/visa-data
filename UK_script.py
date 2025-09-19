#!/usr/bin/env python3
"""
UK Immigration Website Scraper
Downloads HTML content from all subpages on gov.uk/browse/visas-immigration
"""

import requests
from bs4 import BeautifulSoup
import time
import os
from urllib.parse import urljoin, urlparse
import re
from pathlib import Path

class UKScraper:
    def __init__(self, base_url="https://www.gov.uk/browse/visas-immigration", delay=2):
        self.base_url = base_url
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.downloaded_urls = set()
        
    def sanitize_filename(self, url):
        """Create a safe filename from a URL"""
        path = urlparse(url).path
        filename = path.strip('/').replace('/', '_')
        filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
        if not filename.endswith('.html'):
            filename += '.html'
        if filename == '.html' or filename == '':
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
    
    def find_immigration_links(self, content, base_url):
        """Extract immigration-related links from page content"""
        soup = BeautifulSoup(content, 'html.parser')
        links = set()
        
        for link in soup.find_all('a', href=True):
            href = link['href']
            full_url = urljoin(base_url, href)
            
            # Only include links that are part of gov.uk and related to immigration
            if ('gov.uk' in full_url and 
                ('visa' in full_url.lower() or 'immigra' in full_url.lower() or 
                 'citizen' in full_url.lower() or 'work' in full_url.lower() or 
                 'study' in full_url.lower() or 'settle' in full_url.lower() or
                 'asylum' in full_url.lower() or 'refugee' in full_url.lower())):
                # Avoid unwanted file types and fragments
                if not any(skip in full_url for skip in ['#', 'javascript:', 'mailto:', '.pdf', '.doc', '.jpg', '.png', '.mp4']):
                    links.add(full_url)
        
        return links
    
    def discover_all_links(self):
        """Discover all immigration-related links"""
        all_links = set()
        pages_to_check = [self.base_url]
        checked_pages = set()
        max_pages_to_check = 50
        pages_checked = 0
        
        print("Discovering UK immigration pages...")
        
        while pages_to_check and pages_checked < max_pages_to_check:
            current_url = pages_to_check.pop(0)
            if current_url in checked_pages:
                continue
                
            checked_pages.add(current_url)
            pages_checked += 1
            
            print(f"Checking page {pages_checked}/{max_pages_to_check}: {current_url}")
            content = self.get_page_content(current_url)
            
            if content:
                new_links = self.find_immigration_links(content, current_url)
                print(f"  Found {len(new_links)} links on this page")
                
                for link in new_links:
                    if link not in all_links and link not in checked_pages:
                        all_links.add(link)
                        # Add some pages back for deeper discovery
                        if len(pages_to_check) < 20 and pages_checked < 40:
                            pages_to_check.append(link)
            
            time.sleep(self.delay)
        
        print(f"Discovered {len(all_links)} unique UK immigration URLs")
        return sorted(list(all_links))
    
    def download_pages(self, urls, output_dir="uk_immigration_pages"):
        """Download HTML content from all URLs"""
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
            
            time.sleep(self.delay)
        
        print(f"\nDownload complete!")
        print(f"Successfully downloaded: {successful_downloads} pages")
        print(f"Failed downloads: {failed_downloads} pages")
        print(f"Files saved in: {os.path.abspath(output_dir)}")
        
        return successful_downloads, failed_downloads

def main():
    print("UK Immigration Website Scraper")
    print("=" * 35)
    
    scraper = UKScraper(delay=2)
    immigration_urls = scraper.discover_all_links()
    
    if not immigration_urls:
        print("No immigration URLs found. Please check the website structure.")
        return
    
    print(f"\nDiscovered URLs:")
    for i, url in enumerate(immigration_urls, 1):
        print(f"{i:3d}. {url}")
    
    response = input(f"\nProceed with downloading {len(immigration_urls)} pages? (y/N): ")
    if response.lower() != 'y':
        print("Download cancelled.")
        return
    
    scraper.download_pages(immigration_urls)

if __name__ == "__main__":
    main()
